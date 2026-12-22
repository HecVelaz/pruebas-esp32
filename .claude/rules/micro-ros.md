---
paths:
  - "02-imu-ros2/**"
  - "05-gps-ros2/**"
  - "20-brazo-coordinado/**"
  - "25-teleop-pi/**"
---

# micro-ROS (movido desde CLAUDE.md el 2026-12-22)

- **micro-ROS** (`-e serial`): el firmware no imprime por `Serial`, detener el agente antes de flashear, pulsar RST
  después, no correr dos `pio` a la vez sobre el mismo proyecto; `include/wifi_config.h` (no versionado) por PC.
