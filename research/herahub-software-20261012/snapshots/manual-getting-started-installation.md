> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/getting-started/installation.md).

# Installation

Installing RAGAS and granting the permissions it needs.

#### Android

RAGAS ships on the aircraft controller, and updates arrive as an APK.

After installing, grant the two permissions RAGAS checks for on start:

| Permission                         | Why it is needed                                             |
| ---------------------------------- | ------------------------------------------------------------ |
| **Display over other apps**        | Auto-start and alert overlays                                |
| **Battery-optimisation exemption** | Stops the system suspending the link while the screen is off |

[Common Settings](/real-time-robotics/user-guide/settings/common-settings.md) reports which of these is missing.

{% hint style="info" %}
Some manufacturers require an additional toggle in the device's own settings before auto-start will work.
{% endhint %}

#### Linux

Install the package matching your release — Ubuntu 20.04 or 24.04.

#### macOS

Install the application bundle.

#### Updating payload firmware

Payload firmware is updated from inside the application rather than at install time — see [OTA Update](/real-time-robotics/user-guide/settings/ota-update.md).
