# SORA 80 R4 · 电源和唤醒组件

适用于 ESP32-S3 及 ESP-IDF 5.5 项目。把整个 sora_power 目录放到项目的 components 下，在使用方的 idf_component_register 中加入 PRIV_REQUIRES sora_power。代码接管 EXT1 及下列管脚，其他唤醒源仍由应用管理。不要在并发任务中切换电源。

| 功能 | GPIO | 约定 |
|---|---|---|
| 侧键 | 6 | U13 中断，低有效。持续长按可能由 U13 硬关机 |
| 触摸 | 2 / 47 | INT 低有效，RST 外拉高。FPC3 的 19 脚须独立供电给触摸控制器 |
| 电源 | 21 / 48 | RUN_EN 高电平接通 VPER，并通过 R29 使能功放。GPIO48 接 TS2 模拟分压与 KILL，默认高阻无上下拉，仅允许手动关机时开漏拉低 |
| QSPI | 9、10、11、12、13、14、40 | D0、D1、D2、D3、CS、CLK、RST |
| SDMMC | 7、15、16、17、18、8 | D1、D0、CLK、CMD、D3、D2 |
| 音频 | 38、39、41、42 | DOUT、DIN、BCLK、WS |
| ADC | 1 / 3 | NTC 与功放参考 ADC1_CH2。GPIO3 为启动配置脚，复位时应确认其低电平 |
| 触摸总线 | 4 / 5 | I²C SDA、SCL。与 NFC 共用，保持外部上拉 |

## 调用顺序

在 app_main 初期且外设初始化前执行以下代码。深睡唤醒会重新启动，进入应用后根据掩码恢复界面。

```c
#include "sora_power.h"
ESP_ERROR_CHECK(sora_release_kill());
uint64_t source = sora_wake_sources();
ESP_ERROR_CHECK(sora_power_on());
bool from_key = (source & SORA_WAKE_KEY) != 0;
bool from_touch = (source & SORA_WAKE_TOUCH) != 0;
```

1. 根据实际模组初始化显示和触控。唤醒后先读取并清除触摸中断，等按键释放，再接受新的按键操作。若希望保留触摸坐标，应先读控制器，再进行任何复位操作。
2. 准备整机深睡时，先落盘并卸载 SD，静音并停用音频、ADC 和 DMA，避免在 BCLK 仍活动时先停 WS，执行屏幕休眠时序，停止无线通信及外设驱动，释放相应管脚。接着通过 I²C 将触摸控制器设为可中断的低功耗扫描模式，清除旧中断，再释放总线。切勿在播放或写卡过程中断电。
3. 调用 `esp_err_t err = sora_deep_sleep(true);` 启用双源唤醒。未确认触控模组可在显示断电后独立工作、低有效且脉冲足够长时，先用 `false` 仅启用侧键。程序使用 [EXT1 任一低电平唤醒](https://docs.espressif.com/projects/esp-idf/en/v5.3/esp32s3/api-reference/system/sleep_modes.html)，不依赖 MCU 的电容触摸功能。
4. 正常睡眠不返回。唤醒信号未连续 5 次空闲会超时，外设断电后若信号再次有效会中止睡眠。若函数返回，记录错误，重新调用 sora_power_on 并重建外设状态，处理按键或清掉触控中断后再尝试。不要无条件循环重试。

## 主动关机

结束文件写入、关闭音频并释放外设后，可单独调用 `sora_request_off()`。它将外设接口停靠、关闭 RUN_EN，预置 GPIO48 输出锁存值为零，再启用开漏输出。返回 ESP_OK 只说明已发出请求。若仍有电，应停在故障状态并检查反灌和主电源开关，不要自动拉高、复位或重新开启外设。硬件温保独立工作，过温关断可能随时打断写卡。

## 样机测试

- 断开 USB 和调试器，在电池端测待机电流。检查 GPIO21、VPER 及功放 SD_MODE 降到低电平。功放 U2 由 VSYS 供电，深睡期间仍有电压。确认 FPC3 的 19 脚仍有 3.3 V，触摸侧没有从数据线反灌显示电源。代码中的 20 ms 为初始等待值，应按实测电源时序调整。
- 分别执行短按、触摸及双源同时触发，读取唤醒掩码。再测试持续触摸、INT 卡低和 SD 插拔。确认不会连续重启或损坏文件系统。
- 该组件不含具体屏幕、触摸 IC、录音回采和 AEC 算法驱动。主板硬关机后只能依靠供电控制电路重新开机，触摸唤醒仅适用于保留主控与触摸供电的深睡状态。
已随 R4 验证工程编译并链接。尚未烧录或实测。


