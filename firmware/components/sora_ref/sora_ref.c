#include "sora_ref.h"
#include "esp_adc/adc_continuous.h"
#include "esp_attr.h"
#include "freertos/FreeRTOS.h"
#include "soc/soc_caps.h"

#if !CONFIG_IDF_TARGET_ESP32S3
#error "The SORA 80 R4 pin map requires ESP32-S3"
#endif
_Static_assert(sizeof(adc_digi_output_data_t) == SOC_ADC_DIGI_RESULT_BYTES, "Unexpected ADC format");

static adc_continuous_handle_t handle;
static bool running;
static DRAM_ATTR portMUX_TYPE guard = portMUX_INITIALIZER_UNLOCKED;
static DRAM_ATTR uint32_t drops;
static adc_digi_output_data_t dma[SORA_REF_SAMPLES];

static bool IRAM_ATTR on_overflow(adc_continuous_handle_t h,
                                  const adc_continuous_evt_data_t *event, void *ctx)
{
    (void)h;
    (void)event;
    (void)ctx;
    portENTER_CRITICAL_ISR(&guard);
    if (drops != UINT32_MAX) ++drops;
    portEXIT_CRITICAL_ISR(&guard);
    return false;
}

esp_err_t sora_ref_stop(void)
{
    if (!handle) return ESP_OK;
    if (running) {
        esp_err_t err = adc_continuous_stop(handle);
        if (err != ESP_OK) return err;
        running = false;
    }
    esp_err_t err = adc_continuous_deinit(handle);
    if (err == ESP_OK) handle = NULL;
    return err;
}

esp_err_t sora_ref_start(void)
{
    if (handle) return ESP_ERR_INVALID_STATE;
    const adc_continuous_handle_cfg_t memory = {
        .max_store_buf_size = 8 * sizeof(dma),
        .conv_frame_size = sizeof(dma),
    };
    adc_digi_pattern_config_t pattern = {
        .atten = ADC_ATTEN_DB_12,
        .channel = ADC_CHANNEL_2,
        .unit = ADC_UNIT_1,
        .bit_width = SOC_ADC_DIGI_MAX_BITWIDTH,
    };
    const adc_continuous_config_t config = {
        .sample_freq_hz = SORA_REF_RATE_HZ,
        .conv_mode = ADC_CONV_SINGLE_UNIT_1,
        .format = ADC_DIGI_OUTPUT_FORMAT_TYPE2,
        .pattern_num = 1,
        .adc_pattern = &pattern,
    };
    const adc_continuous_evt_cbs_t events = { .on_pool_ovf = on_overflow };
    drops = 0;
    adc_continuous_handle_t candidate = NULL;
    esp_err_t err = adc_continuous_new_handle(&memory, &candidate);
    if (err != ESP_OK) return err;
    handle = candidate;
    err = adc_continuous_config(handle, &config);
    if (err == ESP_OK) err = adc_continuous_register_event_callbacks(handle, &events, NULL);
    if (err == ESP_OK) err = adc_continuous_start(handle);
    if (err == ESP_OK) running = true;
    else (void)sora_ref_stop();
    return err;
}

esp_err_t sora_ref_read(sora_ref_frame_t *frame, uint32_t timeout_ms)
{
    if (!frame) return ESP_ERR_INVALID_ARG;
    frame->count = 0;
    frame->overflows = 0;
    if (!running) return ESP_ERR_INVALID_STATE;
    uint32_t bytes = 0;
    esp_err_t err = adc_continuous_read(handle, (uint8_t *)dma, sizeof(dma), &bytes, timeout_ms);
    portENTER_CRITICAL(&guard);
    frame->overflows = drops;
    portEXIT_CRITICAL(&guard);
    if (frame->overflows) return ESP_ERR_INVALID_RESPONSE;
    if (err != ESP_OK) return err;
    if (!bytes || bytes > sizeof(dma) || bytes % sizeof(dma[0])) return ESP_ERR_INVALID_RESPONSE;
    uint32_t n = bytes / sizeof(dma[0]);
    for (uint32_t i = 0; i < n; ++i) {
        if (dma[i].type2.unit != ADC_UNIT_1 || dma[i].type2.channel != ADC_CHANNEL_2)
            return ESP_ERR_INVALID_RESPONSE;
        frame->raw[i] = dma[i].type2.data;
    }
    frame->count = n;
    return ESP_OK;
}
