> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/user-guide/payload.md).

# Payload

The payload view, its rails, mini views, settings and per-payload behaviour.

Up to **three** payloads can be mounted at once, in the **Front**, **Center** and **Rear** slots. Every camera payload gives you two live pictures — colour and thermal.

One payload is the **main payload view** and fills the screen. The other two sit in fixed corners as **mini payload views**, with the camera rail down the right-hand side and the action toolbar down the left.

#### Camera rail

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FRNxkiVjcTneEpgYYmkSe%2FCamera%20Combo%20Action.png?alt=media&amp;token=b9b772a0-6853-4f9e-a641-31868da80952" alt=""><figcaption></figcaption></figure>

The rail on the **right** works the payload you are looking at.

<table data-search="false"><thead><tr><th>Control</th><th>What it does</th></tr></thead><tbody><tr><td><strong>1 - Camera settings</strong></td><td>Opens the settings for the current picture — see <a href="/real-time-robotics/user-guide/payload/camera-settings.md">Camera Settings</a> and <a href="/real-time-robotics/user-guide/payload/thermal-settings.md">Thermal Settings</a></td></tr><tr><td><strong>2 - Shutter</strong></td><td>Runs the current capture mode: <strong>Capture</strong>, <strong>Record</strong>, <strong>Capture Interval</strong> or <strong>Recording</strong></td></tr><tr><td><strong>3 - Capture / Record switch</strong></td><td>Chooses which of the two the shutter fires</td></tr><tr><td><strong>4 - Gallery</strong></td><td>Opens what has been captured — see <a href="/real-time-robotics/user-guide/gallery.md">Gallery</a></td></tr><tr><td><strong>5 - Focus mode</strong></td><td>Sets how the camera focuses</td></tr><tr><td><strong>6 - Zoom</strong></td><td>Changes the picture scale</td></tr><tr><td><strong>7 - Split view</strong></td><td>Puts the <strong>RGB</strong> and <strong>thermal</strong> pictures side by side</td></tr></tbody></table>

***

#### Zoom

Zoom takes three gestures, so it can be driven roughly or precisely:

| Gesture            | Result                                        |
| ------------------ | --------------------------------------------- |
| **Tap**            | Quick zoom to a preset step                   |
| **Press and hold** | Opens the zoom slider for a continuous change |
| **Pinch**          | Zooms directly on the picture                 |

{% hint style="info" %}
In split view, both pictures are shown at equal size. The slider includes tap buttons to switch between **RGB zoom**, **Thermal zoom**, or **simultaneous zoom for both views**, along with a button to toggle **EIS**.
{% endhint %}

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2F6faWbZYfCfMLALIbuOSr%2FSplit%20Screen.png?alt=media&amp;token=97e04df7-9798-40f1-b618-ae82439b7ebf" alt=""><figcaption><p>Split View with Zoom Controls</p></figcaption></figure>

***

#### Action toolbar

{% columns %}
{% column valign="middle" %}
The toolbar on the **left** holds the flight and payload actions. It shows **at most five items**; tap the **more** icon to expand it and reach the rest.

**Press and hold the more icon** to customise the toolbar. In that state the actions can be rearranged — **drag an icon** to swap it into a new place, or **tap** to move one in or out — so the five you use most stay on the rail and the rest live behind the expander.

{% endcolumn %}

{% column valign="middle" %}

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FtzZKZt7UGc4ANzLV40Ba%2FToolbar%20Custom.png?alt=media&amp;token=7c56637f-6251-4653-adec-a067ad3a914e" alt=""><figcaption></figcaption></figure>

{% endcolumn %}
{% endcolumns %}

***

#### Mini payload views

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FHiPMHqwZGgm7a3TOw4XA%2FPayload%20View%20Tutor.png?alt=media&amp;token=16aafe2b-5714-4c66-a6df-6125223befd4" alt=""><figcaption></figcaption></figure>

The other two payloads sit in the corners. Each slot has its own corner, and **the corner never changes** — so a glance always lands on the same payload.

| Corner           | Payload   |
| ---------------- | --------- |
| **Top-left**     | Rear      |
| **Top-right**    | Center    |
| **Bottom-right** | Front     |
| **Bottom-left**  | FPV / Map |

#### Switching payloads

**Tap a mini view** to make it the main payload view. The payload it replaced does not disappear — the mini view then carries the **thermal picture of the main payload view**, so the colour and thermal sides of the payload you are working with stay on screen together.

A mini view can also be **minimised to an icon** when the main picture matters more than the corner, and restored the same way.

#### Indicators

A mini view carries its own status, so a payload that is working unattended still reports itself:

* **Recording** — that payload is recording
* **Interval** — an interval capture is running on it
* **Gimbal lock** — its gimbal is holding a fixed direction, see [Gimbal](/real-time-robotics/user-guide/payload/gimbal.md)

#### Display

**Fill** and **Fit** are set under **Settings ›** [**Common**](/real-time-robotics/user-guide/settings/common-settings.md) **› Display › Stream Display Mode**.

| Mode     | Behaviour             |
| -------- | --------------------- |
| **Fill** | Crops the edges       |
| **Fit**  | Shows the whole image |

#### Working with a payload

* [LRF](/real-time-robotics/user-guide/payload/lrf.md)
* [Gimbal](/real-time-robotics/user-guide/payload/gimbal.md)
* [Camera Settings](/real-time-robotics/user-guide/payload/camera-settings.md)
* [Thermal Settings](/real-time-robotics/user-guide/payload/thermal-settings.md)
* [FPV](/real-time-robotics/user-guide/payload/fpv.md)

#### Individual payloads

* [HeraSight](/real-time-robotics/user-guide/payload/herasight.md)
* [HeraSight 61T](/real-time-robotics/user-guide/payload/herasight-61t.md)
* [DualSight](/real-time-robotics/user-guide/payload/dualsight.md)
* [OmniSight](/real-time-robotics/user-guide/payload/omnisight.md)

{% hint style="info" %}
The toolbar and rail show only what the mounted payload supports, so a control you saw with one payload may be absent with another. The [Payload Capability Matrix](/real-time-robotics/reference/capability-matrix.md) lists what each one offers.
{% endhint %}
