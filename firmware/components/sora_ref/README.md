# 扬声器回采 · sora_ref

适用于 SORA 80 R4 与 ESP32-S3。将本目录放进 ESP-IDF 5.5 工程的 components 目录，并在使用它的组件里声明 REQUIRES sora_ref。GPIO3 连接功放输出差分滤波后的 AEC_ADC，使用 ADC1_CH2、12 位、12 dB 衰减，目标采样率 48 kS/s。GPIO3 也是启动配置脚，复位期间须保持 RUN_EN 为低。

## 调用顺序

1. 启动结束、VPER 上电并稳定后再启动回采。若使用 GPIO1 的 NTC，先释放 ADC1 单次采样句柄。ADC1 连续模式与单次模式不能同时使用。由同一任务管理全部接口。
2. 调用 sora_ref_start，然后持续读取。每次最多 240 点，按实际 count 处理。按 48 kS/s 估算，缓冲池约容纳 40 ms 数据。不要在读取任务内做阻塞写卡、显示刷新或大量日志输出。
3. 深睡、测温或关断 VPER 之前，先停止读循环并调用 sora_ref_stop。重新启动采集后重新对齐麦克风时间轴。

以下为单次读取片段，放入应用采集任务中。正常情况下应循环读取。

~~~c
#include "sora_ref.h"

static sora_ref_frame_t frame;
ESP_ERROR_CHECK(sora_ref_start());
esp_err_t err = sora_ref_read(&frame, 50);
if (err == ESP_OK) {
    // Consume frame.raw[0 .. frame.count - 1] before the next read.
} else if (err == ESP_ERR_INVALID_RESPONSE) {
    // Discard the old alignment. Log frame.overflows and restart both timelines.
} else if (err != ESP_ERR_TIMEOUT) {
    ESP_ERROR_CHECK(err);
}
ESP_ERROR_CHECK(sora_ref_stop());
~~~

## 丢帧和对齐

- 返回 ESP_ERR_TIMEOUT 表示在指定时间内没有取得数据。ESP_ERR_INVALID_RESPONSE 表示缓冲池溢出或数据格式异常，当前批次作废。overflows 是自启动以来驱动报告的溢出次数，无法由它精确推算缺失采样点数。为防止静默错位，溢出后持续报错，必须停止并重新启动。可在测试时暂停读取 100 ms 验证。
- 输出为带直流偏置的无符号原始 ADC 码，不能直接当作有符号 PCM。先用静音样本估计零点，去直流、调增益，再做带限重采样与延迟补偿。降到 16 kHz 前须把 8 kHz 以上频率充分滤除。
- 采样率配置是目标值。按本机 IDF 5.5 的 adc_hal.c 和 ESP32-S3 adc_ll.h，在 APB 80 MHz、16 分频、触发间隔取整到 52 的条件下，估算为 80 MHz ÷ 16 ÷ 2 ÷ 52 ≈ 48,077 点/秒。ADC 与 I²S 不能假定逐点同步。用扫频或脉冲测相对延迟，长录统计实际采样数差，用自适应重采样保持对齐。
- 该组件只获取回采信号，未包含麦克风驱动、重采样器或 AEC 算法。尚未烧录样机，待验证实际采率、噪声、饱和和时序。

[乐鑫 ESP-IDF 5.5 连续 ADC 文档](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32s3/api-reference/peripherals/adc_continuous.html)
已在 ESP-IDF 5.5 最小调用工程中交叉编译并链接 ESP32-S3 ELF。
