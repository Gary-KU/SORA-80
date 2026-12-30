#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "driver/uart.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "esp_sleep.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "sora_power.h"
#include "sora_ref.h"

static const uart_port_t port = UART_NUM_0;
static bool ready;
static sora_ref_frame_t frame;

static void report(esp_err_t status) {
    if (status != ESP_OK) printf("error %s\n", esp_err_to_name(status));
}

static void power_up(void) {
    esp_err_t status = sora_power_on();
    ready = status == ESP_OK;
    report(status);
}

static void capture(void) {
    esp_err_t err = sora_ref_start();
    if (err != ESP_OK) {
        report(err);
        report(sora_ref_stop());
        return;
    }
    uint32_t count = 0, sum = 0, low = UINT16_MAX, high = 0;
    int64_t start = esp_timer_get_time();
    do {
        err = sora_ref_read(&frame, 100);
        if (err != ESP_OK) break;
        for (size_t i = 0; i < frame.count; ++i) {
            uint16_t code = frame.raw[i];
            if (code < low) low = code;
            if (code > high) high = code;
            sum += code;
        }
        count += frame.count;
    } while (esp_timer_get_time() - start < 1000000);
    int64_t elapsed = esp_timer_get_time() - start;
    esp_err_t stopped = sora_ref_stop();
    report(err);
    report(stopped);
    if (stopped != ESP_OK) ready = false;
    printf("ADC valid=%d samples=%" PRIu32 " elapsed_us=%" PRId64
           " min=%" PRIu32 " mean=%" PRIu32 " max=%" PRIu32
           " overflow_events=%" PRIu32 "\n",
           count && err == ESP_OK && stopped == ESP_OK, count, elapsed,
           count ? low : 0, count ? sum/count : 0, high, frame.overflows);
}

static void sleep_test(bool touch) {
    esp_err_t err = sora_ref_stop();
    if (err != ESP_OK) { report(err); return; }
    printf("Arming EXT1 for %s. Wait for sleep before triggering.\n",
           touch ? "key or touch" : "key only");
    fflush(stdout);
    err = uart_wait_tx_done(port, pdMS_TO_TICKS(300));
    if (err != ESP_OK) { report(err); return; }
    err = sora_deep_sleep(touch);
    /* A successful deep sleep never returns here. */
    printf("Sleep aborted, restoring power.\n");
    report(err);
    power_up();
}

static void execute(const char *cmd) {
    if (!strcmp(cmd, "status")) {
        printf("ready=%d key_n=%d touch_n=%d\n", ready,
               gpio_get_level(GPIO_NUM_6), gpio_get_level(GPIO_NUM_2));
    } else if (!ready) {
        puts("Power or ADC error. Check hardware before manual reset.");
    } else if (!strcmp(cmd, "hard-off")) {
        esp_err_t err = sora_ref_stop();
        if (err != ESP_OK) { report(err); return; }
        puts("Requesting KILL low. Watch VSYS on the scope.");
        fflush(stdout);
        err = uart_wait_tx_done(port, pdMS_TO_TICKS(300));
        if (err != ESP_OK) { report(err); return; }
        ready = false;
        err = sora_request_off();
        if (err != ESP_OK) { report(err); return; }
        vTaskDelay(pdMS_TO_TICKS(1000));
        puts("Still powered. Check backfeed, U13 and Q2. KILL remains low.");
    } else if (!strcmp(cmd, "adc")) {
        capture();
    } else if (!strcmp(cmd, "sleep-key")) {
        sleep_test(false);
    } else if (!strcmp(cmd, "sleep-both")) {
        sleep_test(true);
    } else {
        puts("Commands: status | adc | sleep-key | sleep-both | hard-off");
    }
}

void app_main(void) {
    ESP_ERROR_CHECK(sora_release_kill());
    uint64_t mask = sora_wake_sources();
    printf("SORA R4 cause=%d EXT1=0x%" PRIx64 " key=%d touch=%d\n",
           (int)esp_sleep_get_wakeup_cause(), mask, !!(mask & SORA_WAKE_KEY),
           !!(mask & SORA_WAKE_TOUCH));
    esp_err_t err = uart_driver_install(port, 1024, 0, 0, NULL, 0);
    if (err != ESP_OK) { report(err); return; }
    power_up();
    execute("status");
    execute("help");
    char line[32];
    size_t used = 0;
    bool invalid = false;
    for (;;) {
        uint8_t c;
        int n = uart_read_bytes(port, &c, 1, portMAX_DELAY);
        if (n < 0) { puts("UART failure"); return; }
        if (!n) continue;
        if (c == '\r' || c == '\n') {
            if (invalid) puts("Invalid line");
            else if (used) {
                line[used] = 0;
                execute(line);
            }
            invalid = false;
            used = 0;
            fflush(stdout);
        } else if (c < 32 || c > 126 || used == sizeof(line) - 1) {
            invalid = true;
        } else if (!invalid) line[used++] = (char)c;
    }
}
