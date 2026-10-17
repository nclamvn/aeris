> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/user-guide/flight/top-bar-status.md).

# Top Bar Status

What each top bar indicator shows, and the detail behind it.

The top bar runs across the top of the screen and stays visible in every view. Each indicator summarises one part of the aircraft, and tapping it opens the detail behind that summary.

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FXzAPBNtIUTd6rM4qPmM4%2FTop%20bar%20Status.png?alt=media&amp;token=12e9503a-c6f4-468c-b1bd-d49908e2b02c" alt=""><figcaption></figcaption></figure>

<table data-search="false"><thead><tr><th>Indicator</th><th>Tap to see</th></tr></thead><tbody><tr><td>1 - Notification</td><td>View recent notifications and alerts.</td></tr><tr><td>2 - Flight Mode</td><td>6 Main Flight Mode and Arm state</td></tr><tr><td>3 - RC Status</td><td>RSSI ( Signal / Noise), Bandwidth, Freq</td></tr><tr><td>4 - Battery Status</td><td>Battery Percent, Temp, Voltage, Consumed</td></tr><tr><td>5 - Positioning Status</td><td>RTK / GPS / VIO Status</td></tr><tr><td>6 - Flight Time</td><td>Vehicle Health</td></tr><tr><td>7 - RTH Battery Indicator Bar</td><td>—</td></tr></tbody></table>

#### 1. Notification

{% columns %}
{% column valign="middle" %}
Notification are coloured by severity, in ascending order:

Displays the total number of alerts across all subsystems.
{% endcolumn %}

{% column valign="middle" %}

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2Fi094rk1p0aZpSLQiiN4U%2FStatus%3DWarning%2C%20Count%3DTrue.png?alt=media&amp;token=b8bcb143-46f1-46be-b207-897565a23192" alt=""><figcaption></figcaption></figure>
{% endcolumn %}
{% endcolumns %}

| Colour | Severity                                        |
| ------ | ----------------------------------------------- |
| Grey   | <mark style="color:$info;">Informational</mark> |
| Green  | <mark style="color:$success;">Success</mark>    |
| Yellow | <mark style="color:$warning;">Warning</mark>    |
| Red    | <mark style="color:$danger;">Critical</mark>    |

Tapping opens the notification centre, where messages are de-duplicated, sorted by severity and clear after the condition resolves.

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FczIq83Cz2LYPNwRA1XIq%2FNotification%20Overlay%20-%20Danger.png?alt=media&amp;token=5481bef1-8b1d-4027-8ec8-f763f32dc881" alt=""><figcaption></figcaption></figure>

{% hint style="info" %}
While there are notifications you have not looked at, the frame around the counter **blinks**. It stops once you have opened the notification center.
{% endhint %}

***

#### 2. Flight mode

{% columns %}
{% column valign="middle" %}
Displays the aircraft's flight mode, arm status, and connection status.
{% endcolumn %}

{% column valign="middle" %}

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FpROxStH85Neq8wq7etQi%2FMode%20Badge.png?alt=media&amp;token=55dcb049-2226-4580-9b1a-8c3b7da1d273" alt=""><figcaption></figcaption></figure>
{% endcolumn %}
{% endcolumns %}

The mode the aircraft is currently flying in. Tap to show all main modes; each option carries a description as you select it. See [Flight Mode](/real-time-robotics/user-guide/flight/flight-mode.md).

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FYAB5TERWy50vtXHRqBIz%2FFlight%20Mode%20Overlay.png?alt=media&amp;token=9d541f2d-76c5-417f-aeeb-53467c416120" alt=""><figcaption></figcaption></figure>

***

#### 3. RC Status

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FgTMbZPuTqlkrqHX6Y5fN%2FRC_status.png?alt=media&amp;token=8d2cf197-5934-4061-8248-c8567006f133" alt=""><figcaption></figcaption></figure>

Link quality between the controller and the aircraft.

Tapping opens a per-link breakdown with **signal and noise** for each link, so a degraded link can be told apart from a degraded set.

***

#### 4. Battery

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FhaVHKXf5r66gNwA0eXUk%2FDialog%20Corner%20Battery.png?alt=media&amp;token=e96d4700-34aa-4bcd-a5fa-6cc48263aecf" alt=""><figcaption></figcaption></figure>

Remaining charge for the aircraft battery.

Tapping opens the full battery parameters. Low and critical thresholds, and the action taken at each, are configured in [Battery Settings](/real-time-robotics/user-guide/settings/battery-settings.md).

***

#### 5. Positioning

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FJGHxkqP43xoe81gFPh5O%2FDialog%20Corner.png?alt=media&amp;token=bfacfc27-8237-49f3-ba64-dfb63242cc5b" alt=""><figcaption></figcaption></figure>

The positioning source in use and the quality of its fix.

Tapping shows the **fix type** and the **satellite count**. Where RTK or VIO is providing the position, the indicator reflects that source instead of plain GPS — see [RTK Settings](/real-time-robotics/user-guide/settings/rtk-settings.md).

***

#### 6. Flight Time

Displays the elapsed flight time from when the aircraft is armed until it is disarmed.

{% hint style="info" %}
Tapping **Flight Time** opens the **Vehicle Health** panel rather than a breakdown of the time estimate.
{% endhint %}

***

#### 7. RTH Battery Indicator Bar

Shows the current battery level, the battery required to safely return to the Home Point, and the estimated remaining flight time.
