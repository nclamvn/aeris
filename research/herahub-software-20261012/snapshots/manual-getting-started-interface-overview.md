> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/getting-started/interface-overview.md).

# Interface Overview

The main views RAGAS works in, and what sits on screen at all times.

RAGAS provides a unified flight control interface. Several elements remain visible throughout the flight, while different views and panels can be accessed as needed. This page provides a brief tour of the interface — each view is covered in more detail in its own section of the [User Guide](/real-time-robotics/user-guide.md).

#### Always on Display

<table data-card-size="large" data-column-title-hidden data-card-wrap="false" data-view="cards"><thead><tr><th>Layout</th><th>Shows</th><th data-hidden data-card-cover data-type="image">Cover image</th></tr></thead><tbody><tr><td><a href="/real-time-robotics/user-guide/flight/top-bar-status.md">Top Bar Status</a></td><td>Arm state, GPS fix, link quality, battery, remaining time and flight mode. Tap any indicator for its detail popup.</td><td data-object-fit="contain"><a href="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FQHtcLxCc3ubeheIIFT6L%2FTop%20Bar%20Combo.png?alt=media&amp;token=21a7d8ec-05de-483a-8a4e-b71488489b7c">Top Bar Combo.png</a></td></tr><tr><td><a href="/real-time-robotics/user-guide/flight/bottom-hud.md">Bottom HUD</a></td><td>Altitude, ASL, speed, vertical speed, wind, home distance and compass, updating live.</td><td data-object-fit="contain"><a href="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FeZZoJXyzkJCoQwLBRbG0%2FCenter%20Bottom.png?alt=media&amp;token=feda1cc7-3b72-488e-8ef9-cbef424a4d84">Center Bottom.png</a></td></tr></tbody></table>

#### Payload View

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FbdgALVoR8yA6tDua6mPa%2FPayload%20View%20Screen.png?alt=media&amp;token=10ce1456-4487-4b85-92c5-538e5b62ac46" alt=""><figcaption></figcaption></figure>

The live stream from the payload you are working with.

The **left edge** carries the toolbar likegimbal,  LRF, AIDetection  and the **right edge** carries the actions for that payload, showing only what the mounted payload supports.

The **corner thumbnails** hold the views that are not currently in the main area: the other payloads mounted on the HERA aircraft, and the map. Tap a thumbnail to swap it into the main area.

Each camera payload gives you a colour and a thermal picture, which you can arrange as picture-in-picture or side by side. See [Payload](/real-time-robotics/user-guide/payload.md).

#### Map View

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2F7fMuaNH94Q2YtBeJmu6p%2FMap%20Screen.png?alt=media&amp;token=941c5807-90dd-4bde-8343-9b9fbf47df0a" alt=""><figcaption></figcaption></figure>

Your situational picture — satellite or road base layers with the aircraft, home, mission route, geofences, pinpoints, laser targets and radar returns drawn over them.

The map shares the corner with the payload views, so promote it whenever you need the larger picture. See [Map](/real-time-robotics/user-guide/map.md).

#### Mission Panel

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FhhOOrKEWatprSibbeCU6%2FMission%20Screen.png?alt=media&amp;token=1bcd4649-8947-4a48-9d6f-23c4ad24935d" alt=""><figcaption></figcaption></figure>

A sidebar listing the mission item by item, alongside the toolbar you use to build it — waypoints and the automated survey patterns.

**Mission statistics** sit with the panel and update as you edit: estimated distance, estimated time and photo count. From here you also save, reopen and upload the mission. See [Mission](/real-time-robotics/user-guide/mission.md).

#### Gallery

A grid of everything captured, from both the payload and the device. Tap an item to open its detail view, with file info, the capture location and the alert metadata where one applies. See [Gallery](/real-time-robotics/user-guide/gallery.md).

#### Settings Sidebar

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FZl6lev4CaqfzVOV15dvo%2FSetting%20Sidebar%20-%20Drone%20-%20RTH(Preset).png?alt=media&amp;token=daa45084-1fa5-4507-a203-71dd255190e8" alt=""><figcaption></figcaption></figure>

A sidebar listing the settings pages — aircraft, payload, controller, links, storage and firmware. Selecting an entry opens that page beside the list. See [Settings](/real-time-robotics/user-guide/settings.md).
