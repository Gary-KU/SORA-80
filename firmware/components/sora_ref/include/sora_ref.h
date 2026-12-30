#pragma once

#include "esp_err.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum { SORA_REF_RATE_HZ = 48000, SORA_REF_SAMPLES = 240 };

typedef struct {
    uint16_t raw[SORA_REF_SAMPLES];
    uint32_t count;
    uint32_t overflows;
} sora_ref_frame_t;

/* One owner task. Release ADC1 oneshot before starting continuous mode. */
esp_err_t sora_ref_start(void);
/* ESP_ERR_INVALID_RESPONSE means discontinuity. Stop and restart to resync. */
esp_err_t sora_ref_read(sora_ref_frame_t *frame, uint32_t timeout_ms);
/* Call before powering down VPER or using the NTC ADC channel. */
esp_err_t sora_ref_stop(void);

#ifdef __cplusplus
}
#endif
