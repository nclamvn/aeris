> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/reference/known-limitations.md).

# Known Limitations

Behaviour that is intentional, and where it is explained.

The behaviour below is intentional. If something on this list surprises you, the linked page explains why it works that way.

| Behaviour                                                                       | Explained in                                                                             |
| ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| 61T zoom is entirely digital; the lens is fixed                                 | [HeraSight 61T](/real-time-robotics/user-guide/payload/herasight-61t.md)                 |
| Avoidance brakes rather than routing around an obstacle                         | [Obstacle Sensing](/real-time-robotics/user-guide/settings/obstacle-sensing-settings.md) |
| Offline regions are squares or circles only                                     | [Offline Map](/real-time-robotics/user-guide/map/offline-map.md)                         |
| Place-name search and weather need a network; cached tiles and terrain do not   | [Map Layer](broken://pages/K9oPst4gxgR8p4cxXE4y)                                         |
| Tapping Remaining Time opens Vehicle Health                                     | [Top Bar Status](/real-time-robotics/user-guide/flight/top-bar-status.md)                |
| The toolbar shows only what the mounted payload supports                        | [Capability Matrix](/real-time-robotics/reference/capability-matrix.md)                  |
| Radiometry, isotherms and spot temperature need a radiometric camera            | [Thermal Settings](/real-time-robotics/user-guide/payload/thermal-settings.md)           |
| OTA will not run while the drone is armed                                       | [OTA Update](/real-time-robotics/user-guide/settings/ota-update.md)                      |
| Some configuration pages need an authorised account                             | [Advance Settings](/real-time-robotics/user-guide/settings/advance-settings.md)          |
| Auto-start is Android only                                                      | [Common Settings](/real-time-robotics/user-guide/settings/common-settings.md)            |
| Voice alerts fall back to visual where no voice model exists                    | [Common Settings](/real-time-robotics/user-guide/settings/common-settings.md)            |
| Fences, failsafe actions and avoidance braking are carried out by the autopilot | [Geofence](/real-time-robotics/user-guide/mission/geofence.md)                           |
