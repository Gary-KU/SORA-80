#include "sora_power.h"
#include "sdkconfig.h"
#include "driver/gpio.h"
#include "driver/rtc_io.h"
#include "esp_sleep.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#if !CONFIG_IDF_TARGET_ESP32S3
#error "SORA 80 R4 requires ESP32-S3"
#endif

#define TRY(expr) do { esp_err_t err_ = (expr); if (err_ != ESP_OK) return err_; } while (0)
#define SORA_PIN_MASK(g) (UINT64_C(1) << (g))
#define RUN GPIO_NUM_21
#define KEY GPIO_NUM_6
#define TOUCH GPIO_NUM_2
#define KILL_PIN GPIO_NUM_48

static void delay_ms(uint32_t ms)
{
    vTaskDelay(pdMS_TO_TICKS(ms) + 1);
}

static esp_err_t configure(uint64_t mask, gpio_mode_t mode)
{
    const gpio_config_t c = {
        .pin_bit_mask = mask, .mode = mode,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE
    };
    return gpio_config(&c);
}

static esp_err_t park_switched_bus(void);

esp_err_t sora_release_kill(void)
{
    /* TS2 drives an analog node. Never enable digital input or internal bias.
     * Sleep selectors cover light sleep. Deep sleep and reset rely on the
     * external network when the digital domain powers down. */
    TRY(configure(SORA_PIN_MASK(KILL_PIN), GPIO_MODE_DISABLE));
    TRY(gpio_sleep_set_direction(KILL_PIN, GPIO_MODE_DISABLE));
    TRY(gpio_sleep_set_pull_mode(KILL_PIN, GPIO_FLOATING));
    return gpio_sleep_sel_en(KILL_PIN);
}

esp_err_t sora_request_off(void)
{
    TRY(park_switched_bus());
    TRY(gpio_set_level(RUN, 0));
    delay_ms(20);
    /* Preload zero before enabling the open-drain output. */
    TRY(gpio_set_level(KILL_PIN, 0));
    return configure(SORA_PIN_MASK(KILL_PIN), GPIO_MODE_OUTPUT_OD);
}

static esp_err_t wake_inputs(void)
{
    TRY(sora_release_kill());
    TRY(rtc_gpio_deinit(KEY));
    TRY(rtc_gpio_deinit(TOUCH));
    TRY(configure(SORA_WAKE_KEY | SORA_WAKE_TOUCH, GPIO_MODE_INPUT));
    /* Touch reset idles high via R48. */
    return configure(SORA_PIN_MASK(47), GPIO_MODE_DISABLE);
}

static esp_err_t park_switched_bus(void)
{
    /* ADC1, SDMMC, LCD and I2S. Keep the amplifier clocks quiet. */
    const uint64_t pins = SORA_PIN_MASK(1) | SORA_PIN_MASK(3) |
        (UINT64_C(0xfff) << 7) | (UINT64_C(0x1f) << 38);
    TRY(gpio_set_level(GPIO_NUM_41, 0));
    TRY(gpio_set_level(GPIO_NUM_42, 0));
    TRY(gpio_set_level(GPIO_NUM_38, 0));
    const uint64_t audio = SORA_PIN_MASK(41) | SORA_PIN_MASK(42) | SORA_PIN_MASK(38);
    TRY(configure(audio, GPIO_MODE_OUTPUT));
    return configure(pins & ~audio, GPIO_MODE_DISABLE);
}

uint64_t sora_wake_sources(void)
{
    if (esp_sleep_get_wakeup_cause() != ESP_SLEEP_WAKEUP_EXT1) return 0;
    return esp_sleep_get_ext1_wakeup_status() & (SORA_WAKE_KEY | SORA_WAKE_TOUCH);
}

esp_err_t sora_power_on(void)
{
    TRY(wake_inputs());
    TRY(park_switched_bus());
    TRY(gpio_set_level(RUN, 0));
    TRY(configure(SORA_PIN_MASK(RUN), GPIO_MODE_OUTPUT));
    TRY(gpio_set_level(RUN, 1));
    delay_ms(20); /* Starting value; check VPER and SD_MODE on the prototype. */
    return ESP_OK;
}

static bool idle(bool touch)
{
    return gpio_get_level(KEY) && (!touch || gpio_get_level(TOUCH));
}

esp_err_t sora_deep_sleep(bool touch_wake)
{
    TRY(wake_inputs());
    /* A stuck-low source must not create an immediate reboot loop. */
    unsigned high_samples = 0;
    for (unsigned i = 0; i < 100 && high_samples < 5; ++i) {
        delay_ms(10);
        high_samples = idle(touch_wake) ? high_samples + 1 : 0;
    }
    if (high_samples < 5) return ESP_ERR_TIMEOUT;

    const uint64_t mask = SORA_WAKE_KEY | (touch_wake ? SORA_WAKE_TOUCH : 0);
    TRY(esp_sleep_disable_ext1_wakeup_io(0));
    TRY(esp_sleep_enable_ext1_wakeup_io(mask, ESP_EXT1_WAKEUP_ANY_LOW));
    TRY(park_switched_bus());
    TRY(gpio_set_level(RUN, 0)); /* R39 maintains OFF with the digital domain off. */
    delay_ms(20);
    if (!idle(touch_wake)) return ESP_ERR_INVALID_STATE;
    return esp_deep_sleep_try_to_start();
}



