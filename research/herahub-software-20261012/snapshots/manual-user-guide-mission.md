> For the complete documentation index, see [llms.txt](https://rtrobotics.gitbook.io/real-time-robotics/llms.txt). Markdown versions of documentation pages are available by appending `.md` to page URLs; this page is available as [Markdown](https://rtrobotics.gitbook.io/real-time-robotics/user-guide/mission.md).

# Mission

Planning, uploading and running automated missions.

A mission is an ordered list of items uploaded to the aircraft and flown in Auto mode. The **Mission** screen is where that list is built: the map fills the screen, the plan's statistics sit across the top, and the tools and the item list sit down the right-hand side.

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FsM6U9TJ2NSOEwtVaPocz%2FMission%20Screen.png?alt=media&#x26;token=8773ca31-c5ac-4843-a245-1cd1b003835d" alt=""><figcaption><p>The Mission screen</p></figcaption></figure>

#### Mission statistics

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FfGFWI47El3B2f4sx7gaS%2FMission%20Bar.png?alt=media&amp;token=6b8a437e-61cb-4a75-b8f6-7eedb9495739" alt=""><figcaption></figcaption></figure>

The statistics bar summarises the whole plan and recalculates after every edit, so the effect of moving a waypoint or widening a pattern is visible immediately.

| Reading       | What it tells you                                              |
| ------------- | -------------------------------------------------------------- |
| **Waypoints** | How many items the mission contains                            |
| **Distance**  | Total ground distance the route covers                         |
| **Est. time** | How long the mission is expected to take at the planned speeds |
| **Area**      | Ground area enclosed by a survey or scan pattern               |
| **Photos**    | How many images the mission's camera actions will capture      |
| **Interval**  | The spacing between those captures along the route             |

{% hint style="info" %}
**Est. time** is a plan figure. Wind, hold times and camera actions all move the real number, so treat it as a guide when you check it against the remaining battery.t.
{% endhint %}

**Saving the plan**

The large circular **Save** button beside the statistics stores the mission in the library, under a name you give it. Saving is local to the controller — it does not send anything to the aircraft. To fly the plan, [upload it](#upload-to-drone).

***

#### The tool panel

{% columns %}
{% column %}

<div align="center"><figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FR4kven7wtqOVYZDU0xJ7%2FMission%20Sidebar.png?alt=media&amp;token=f6fa315b-9d2b-4c76-b6b4-6d7bdaf82865" alt=""><figcaption></figcaption></figure></div>

{% endcolumn %}

{% column %}

| Tool         | What a tap creates                                                                                              |
| ------------ | --------------------------------------------------------------------------------------------------------------- |
| **Fence**    | A task area or GEO zone boundary                                                                                |
| **Takeoff**  | The takeoff point the mission starts from                                                                       |
| **Waypoint** | A single point on the route. Tap again for each following point                                                 |
| **Pattern**  | A survey, corridor, structure or orbit shape. Tap out the area or centre and RAGAS generates the path across it |
| **RTH**      | The return point the mission finishes at                                                                        |

{% endcolumn %}
{% endcolumns %}

The tools run down the right-hand side of the screen. Select one, then **tap the map where the item belongs** — nothing is placed until a tool is active, so panning and zooming stay safe while you plan.

**Takeoff** must be the first item in the mission. Until a Takeoff item is added, all other mission tools are hidden, except for **GeoFence**.

The tool stays selected until you deselect it, so a run of waypoints can be laid down with consecutive taps. Existing items can be dragged to a new position, or opened from the item list to be edited by value.

See [Waypoints and Patterns](/real-time-robotics/user-guide/mission/waypoints-and-patterns.md) for the per-item parameters and camera actions, and [Geofence](/real-time-robotics/user-guide/mission/geofence.md) for what each fence kind enforces.

***

#### The mission item list

{% columns %}
{% column %}

The list always begins with **PreFlight Setup** — the mission-wide settings applied before the route starts, rather than a place the aircraft flies to. Everything after it is the route itself, renumbered automatically whenever an item is inserted, reordered, or deleted.

Below the tools, the item list shows the mission in the order it will be flown. Tap an item to expand it and edit its parameters; the corresponding waypoint on the map is highlighted when selected. Swipe an item from right to left to delete it.

{% hint style="info" %}
The GeoFence list always begins with **Safety Settings** — mission-wide safety configurations applied before the route starts, rather than a location the aircraft flies to. GeoFence items are listed separately below it.\
\
For more information, see **GeoFence**.
{% endhint %}
{% endcolumn %}

{% column %}

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FqMRGNM2LjafcMxuTRNe8%2FMission%20List.png?alt=media&amp;token=4f3387c5-a7a8-45fb-9403-b61811d31c05" alt=""><figcaption></figcaption></figure>
{% endcolumn %}
{% endcolumns %}

***

#### Importing a mission

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FbsUj6j5jnyolX9tiGRCK%2FImport%20Mission%20Screen.png?alt=media&amp;token=93eb9315-7671-4912-a3aa-56b4aca46f95" alt=""><figcaption></figcaption></figure>

A plan does not have to be drawn from scratch. A mission can be brought in from either source:

* **The library** — a mission saved earlier on this remote controller
* **A file on the remote controller** — a mission file copied onto the device, for plans prepared elsewhere or shared between crews

The imported plan opens on the map exactly like one you drew, ready to be edited before it is uploaded.

***

#### Upload to Drone

{% columns %}
{% column %}
**Upload to Drone** sends the finished plan to the aircraft. Until it completes, the aircraft holds no mission — a saved plan and an uploaded plan are two different things.
{% endcolumn %}

{% column valign="middle" %}

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2Fh1qUPx6wAIYgz12yeknr%2FButton.png?alt=media&amp;token=d564d0c1-d078-4e1b-a9c9-f83eb7f90eb3" alt=""><figcaption></figcaption></figure>
{% endcolumn %}
{% endcolumns %}

{% hint style="warning" %}
Uploading replaces whatever mission the aircraft is already holding. Only one mission is stored on board at a time.
{% endhint %}

***

#### Running the mission

Once the upload succeeds, the mission is flown from the flight screen rather than from the Mission screen. Leaving the planner does not lose it — the mission stays on board, and a **mission progress** display appears over the flight view showing where the aircraft is in the plan: which item it is flying to, how many remain, and how much of the route is left to cover.

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2FGPnO2olZZ00ksev6QUoM%2FMission%20Mini%20Overlay.png?alt=media&amp;token=3d1b98c9-442b-4870-ab2d-f518d74ba5ff" alt=""><figcaption></figcaption></figure>

The **play** button on that display starts the mission. From there the same control set handles the rest of the flight.

<figure><img src="https://3089852641-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F2mF8UbN4LMH1w9ArPrur%2Fuploads%2F9quxw6lXOZImp4Albdzr%2FMission%20Play%20Overlay.png?alt=media&amp;token=2df19c33-d2b6-4d2b-a948-c682d3a92e62" alt=""><figcaption><p>Mission Complete</p></figcaption></figure>

| Control          | What it does                                                                                       |
| ---------------- | -------------------------------------------------------------------------------------------------- |
| **Play**         | Starts the uploaded mission, or resumes a paused one                                               |
| **Pause**        | Holds the aircraft where it is. The mission is kept, and **Play** picks it up from the same item   |
| **Abort**        | Ends the mission run                                                                               |
| **Edit mission** | Reopens the plan for changes                                                                       |
| Restart misson   | Restarts the completed mission, allowing the aircraft to fly the mission again from the beginning. |

{% hint style="info" %}
**Pause** and **Abort** are different in kind. A pause keeps the aircraft's place in the mission; an abort gives it up.
{% endhint %}

Editing a mission that is already on the aircraft follows the same rule as planning one: the changed plan has to be uploaded again before the aircraft will fly it.

**Drone Go To** sends the aircraft to a chosen item in the mission instead of the one it would fly to next. Only two kinds of item can be chosen:

* **The current item** — the one the aircraft is flying to now
* **A past item** — one it has already flown

Items in that range cannot be edited. They are a record of what the aircraft has done, so they can be flown to again but not changed.

***

* [Waypoints and Patterns](/real-time-robotics/user-guide/mission/waypoints-and-patterns.md)
* [Geofence](/real-time-robotics/user-guide/mission/geofence.md)
* [Mission Terrain](/real-time-robotics/user-guide/mission/mission-terrain.md)
