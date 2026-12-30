#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#ifdef __cplusplus
extern "C" {
#endif

#define SORA_WAKE_KEY    (UINT64_C(1) << 6)
#define SORA_WAKE_TOUCH  (UINT64_C(1) << 2)

/* First action in app_main. Leave the TS2 divider unperturbed. */
esp_err_t sora_release_kill(void);
/* After peripherals are stopped, assert KILL low and wait for power loss.
 * ESP_OK means the request was sent, not that power actually fell. */
esp_err_t sora_request_off(void);
/* Call before pin or bus initialization, including after deep sleep. */
uint64_t sora_wake_sources(void);
esp_err_t sora_power_on(void);
/* Caller must first stop and release all peripherals on switched rails.
 * Returns only on failure. To recover call sora_power_on and reinit drivers. */
esp_err_t sora_deep_sleep(bool touch_wake);

#ifdef __cplusplus
}
#endif
