![RAGAS](https://raw.githubusercontent.com/Real-Time-Robotics/ragas-release/main/RTR-Git-Banner.png)

## RAGAS 4.0.14

### 3D Terrain Map

- **The Ground, Not a Flat Picture**: A new 3D view in the map type picker — over satellite imagery or the road map — draws the real shape of the terrain under your mission, so a valley reads as a valley and a ridge as a ridge.
- **Plan On the Surface**: Waypoints and survey boundaries sit on the ground where you put them. Drag a waypoint across the terrain, or drag its altitude handle to raise and lower it, and the flight line follows the hillside underneath.
- **Edit From Any Angle**: Mission points can be placed and moved whatever the camera's tilt, and a structure scan appears on the terrain as you tap its corners out. Pattern handles and a "T" takeoff marker look the same as on the 2D map.
- **Follow the Aircraft**: The camera can track the drone as it flies, turning with it, instead of leaving you to chase it by hand.
- **Never Inside the Hill**: The view keeps a safe margin above the ground as you zoom and tilt, and opens looking down on the site rather than edge-on into it.
- **Quick to Come Back To**: Switching to 2D and back keeps your 3D camera where you left it, and terrain tiles are cached so revisited ground loads without waiting on the network.
- **Where It Runs**: Android controllers with 64-bit ARM hardware. On anything else the 3D button is simply not offered, rather than shown and then failing.

### Mission Planning — Matched to QGroundControl

- **Surveys Laid Out the Way QGC Lays Them**: Opening a QGroundControl `.plan` now reproduces the same grid — same angle, same line count, same spacing phase. A survey that used to come out a quarter turn from the angle you typed now lies where you asked for it.
- **Correct Area, Time and Photos**: Three numbers in the mission summary were wrong. Area was reported 100× too small, Est. Time was computed at a hover speed nothing in the app ever sets instead of your cruise speed, and Photos showed the selected pattern's count rather than the whole mission's. All three are now right, and a mission with two surveys adds them up.
- **Photo Counts You Can Trust**: Camera trigger spacing no longer applies the frontal overlap a second time, shots are rounded per transect the way QGC rounds them, and a camera with no usable footprint now reports no triggering instead of an absurd number. **Expect survey shot counts to differ from earlier versions** — these are the corrected figures, and the hover-and-capture points generated along each line moved with them.
- **Camera Commands Reach the Autopilot**: Camera trigger, image capture and video capture commands in a mission are now sent to ArduPilot as they are, the way QGC sends them. Previously they were replaced with empty placeholders on upload, so the autopilot never fired the camera on its own.
- **Layout Settings Survive a Round Trip**: Entry corner, alternate transects and split-concave polygons are now written on export and read back on import, so a saved mission reopens as the grid you saved instead of being re-laid from a default corner.
- **Takeoff Placed by Tap Counts**: Dropping the takeoff point on the map now recalculates distance, time and photos immediately.
- **Easier Figures to Read**: Distance and Area in the summary bar drop the thousands separator and their columns are wider, so numbers stop being clipped mid-figure.

### Drawing and Placing Patterns

- **Draw the Shape You Mean**: Surveys and structure scans can be drawn as a square, a circle or a free polygon. Press and drag on the map to draw, and a circle gets a radius handle you can pull.
- **Move and Rotate a Whole Pattern**: Survey, corridor scan and structure scan can be moved and rotated from their panel, and a survey or structure scan can also be dragged by a handle in its middle. Orbits can be moved the same way.
- **Type the Exact Position**: Waypoints, takeoff and pattern corners have latitude and longitude fields and a nudge pad, so a point can be set to a surveyed coordinate or moved a step at a time.
- **Sensible Sizes**: Survey, corridor and structure patterns are kept between 30 m and 3 km, so a stray drag cannot shrink a pattern to nothing or stretch it across the map.
- **See Which Way It Flies**: Arrows along the mission legs and survey lines show the direction of flight, and waypoints and pattern start/end points are numbered the way the aircraft will reach them.
- **Choose How It Takes Off**: Safe Takeoff climbs to the safe takeoff altitude before heading to the first point. Direct Ascent climbs straight to the first point's altitude, then flies level to it.

### Altitude per Waypoint

- **Each Waypoint Its Own Altitude Mode**: A waypoint can fly relative to launch, above terrain, or at an absolute (AMSL) altitude, chosen in its own panel. The mode is saved with the waypoint and survives export and import.
- **Above Terrain, Calculated for You**: For terrain-following waypoints, RAGAS works out the AMSL altitude from elevation data. A mission whose terrain could not be fetched is not exported with a wrong altitude.
- **Explained at a Glance**: The Pre-flight Setup panel illustrates what each altitude mode measures from, and says when an internet connection is needed to fetch elevation data.

### Camera and Photos

- **Camera Commands on a Waypoint**: A waypoint can now start image capture, with an interval and a photo count, or stop it — the same commands QGC offers.
- **Trigger Distance 0 in Manual**: A Manual camera on a survey or corridor scan accepts a Trigger Distance of 0, so the photos can be taken another way — for example by time from a waypoint command. The planner then shows the photo count as `--` rather than a misleading 0.
- **Photos Taken vs Planned**: While a mission flies, the Photos figure shows the shots the aircraft actually reported against the number planned, for example `37/120`. A mission with no planned count shows the shots taken so far.
- **More Capture Options**: Surveys offer hover-and-capture, refly at 90° and images in turnarounds, and the hover time at each photo can be set from 1 to 60 seconds.
- **More Built-in Cameras**: RTR HeraSight 61T and Geocue LiDAR TV641 are now in the camera list. Default front and side overlap are now 80%.
- **Warned Before It Is Too Fast**: When the flight speed and trigger spacing would ask the camera to fire faster than it can, the camera panel says so.

### Flying the Mission

- **Ground Clearance Chart**: The Play Mission panel shows the terrain around the aircraft with your planned altitude line over it and the path already flown. The height above ground is read from the actual terrain under the drone, not the takeoff point.
- **Camera Footprint on the Map**: The ground each photo covers is drawn under the drone as it flies, and the footprints already taken stay on the map, even when the plan is cleared. Turn it off in Display Settings → Show Camera Footprint.
- **GSD You Can Rely On**: The GSD in the Play Mission panel now comes from the mission's own camera patterns. Previously it depended on which item happened to be selected when you uploaded, so it sometimes vanished and sometimes showed a value from another survey.
- **Resume Where It Stopped**: An interrupted mission resumes at the waypoint it last reached, not the one after it, so no ground is skipped.

### GeoFence and Safety

- **Circle Fence Around Home**: A circular fence can be set around the home point, and the fence editor has been reworked to be easier to edit.
- **Reboot the Aircraft From RAGAS**: When a change only takes effect after a restart, RAGAS offers to reboot the aircraft and tells you if the reboot fails.

### Payloads From Definition Files

- **Describe a Payload, Get a Screen**: A payload described by a definition file gets its own settings panel and controls, laid out the same way as HeraSight.
- **Cameras Found Automatically**: Cameras on the payload are discovered and identified on their own, and the settings for each camera sit in one panel.
- **Aim, Track and Detect**: Tap the video to aim the gimbal, drive it from the RC, draw a box to track a target, and turn object detection on or off. Starting tracking turns detection off so the two do not compete.
- **Clear When a Command Fails**: Every failed command is reported with a message, not only the first one.

### Drone Health and System Logs

- **Says Exactly What Is Wrong**: Health notifications now name the failing sensor, device, channel or value as ArduPilot reports it, instead of a generic "a sensor".
- **What to Do, in Plain Words**: Each issue explains its impact and what to do about it, in English, Vietnamese and Japanese, matching what the firmware actually does.
- **From Alert to Detail in One Tap**: Open a notification to see its System Logs entry with the original firmware message and a plain-language diagnosis.
- **A Feed That Stays Current**: Severity follows the firmware. A refused arm or a PreArm reason clears once it no longer applies, instead of staying pinned, and GPS or RC loss is only reported when the aircraft says so.

### Gallery

- **Find Photos Faster**: Filter the gallery and select several items at once, with more detail shown for each file.
- **Asks Before It Looks**: RAGAS asks for permission before reading photos on the device, and the album on the opening screen shows only the photos stored on this device.
- **Zoom Without Fighting the Swipe**: Pinching to zoom in the viewer no longer flips to the next photo.

### Thermal Palette (HeraSight)

- **Step the Band Exactly**: Touching a temperature thumb opens a small `+` / `−` card beside it. One tap is one step; hold it and it accelerates. On a narrow track a single pixel is worth more than half a degree and a fingertip covers twenty, so dragging could never land on a value — now it can.
- **Gets Out of the Way**: The card folds away on the first touch anywhere else, and on its own after a few seconds, so it never sits over the video. That outside touch still does its job — aiming the gimbal, pressing a button on a panel — instead of being swallowed by the control you just left.
- **Points the Right Way**: Value tags and the stepper open on whichever side of the pane has room, and the slider now measures the camera rail beside it, so it no longer tucks itself under the controls.

### Fixes

- **Gallery Opens Again**: Fixed a crash when opening the on-device photo album from a payload screen.
- **Mission Thumbnails**: Saved missions no longer get a black thumbnail in the Mission Library.
- **Map Tiles Recover**: Map tiles that failed to load while the network was down are fetched again once it returns.
