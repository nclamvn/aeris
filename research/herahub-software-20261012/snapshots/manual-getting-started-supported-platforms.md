> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/getting-started/supported-platforms.md).

# Supported Platforms

Operating systems and what differs between them.

Android is the primary field platform and ships pre-installed on the aircraft controller. The Linux and macOS builds are intended for planning, review and desk work.

#### What each platform offers

| Capability                                      | Android | Linux | macOS |
| ----------------------------------------------- | :-----: | :---: | :---: |
| Flight control, telemetry, mission planning     |    ●    |   ●   |   ●   |
| Payload video and camera control                |    ●    |   ●   |   ●   |
| Offline maps, weather, terrain                  |    ●    |   ●   |   ●   |
| Push-to-talk, broadcast, chat                   |    ●    |   ●   |   ●   |
| Remote ID scanning                              |    ●    |   —   |   —   |
| Auto-start after boot                           |    ●    |   —   |   —   |
| Controller button mapping and calibration       |    ●    |   ●   |   ●   |
| Side-by-side production and development install |    ●    |   ●   |   ●   |

Linux packages target **Ubuntu 20.04** and **Ubuntu 24.04**.

#### Running two builds at once

Production and development builds can be installed on the same device simultaneously. They keep separate settings, mission libraries and media.
