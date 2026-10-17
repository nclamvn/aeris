> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/user-guide/mission/waypoints-and-patterns.md).

# Waypoints and Patterns

Building a route from waypoints and automated survey patterns.

A mission is built from individual waypoints, automated patterns, or a combination of the two.

#### Waypoints

**Editing**

Create, insert, move and delete waypoints from either the map or the [mission item list](/real-time-robotics/user-guide/mission.md). The route is redrawn and the items renumbered after every change.

{% hint style="info" %}
Every mission has exactly one **Takeoff** item, and it always comes first.
{% endhint %}

**Per-item parameters**

* Altitude
* Flight speed
* Hold time
* Yaw angle and yaw speed
* Heading lock

**Camera actions on a waypoint**

A waypoint can carry a camera action: take a photo, capture photos at an interval, start or stop recording, adjust zoom, or set the gimbal orientation. Interval captures take a count, an interval and a total.

{% hint style="info" %}
Zoom actions hold separate values for the colour and thermal pictures — setting one does not change the other.
{% endhint %}

#### Patterns

**Available patterns**

Survey · Corridor Scan · Structure Scan · Orbit · Orbit 3D

**Configuration**

* **Camera** — including custom camera definitions
* **Framing** — landscape or portrait
* **Front-lap** and **side-lap** percentages
* **Radius** and **angle**

Draw the area you want covered and RAGAS generates a flight path across it. The resulting distance, time and photo count appear in the [mission statistics](/real-time-robotics/user-guide/mission.md).
