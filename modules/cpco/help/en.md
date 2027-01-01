# Coordination

The pilots’ availability and the airline’s assignments, in the Company application: declare your week, see who is free, assign a pilot, read back what was done. All times are in UTC.

## How to use

<a id="cpco-dispos"></a>**My availability.** Declare your week slot by slot: “Add a slot” asks for a group (Available, Exercise, Busy, Unavailable), a category, one or more days and the times, or “All day”. A slot that covers another one replaces it; when both have the same category and overlap or touch, they become one. The sheet says so before the button. Touch a slot to edit or remove it; “Undo” puts it back. On a computer, the week is a timeline: choose a category, then drag in a column to place a slot, across to place it on several days; drag a slot to move it, its edge to stretch it, even past midnight. A click opens the sheet, Esc gives the gesture up, and “Undo” reverts it. When the week is empty and the previous one is not, “Same as last week” copies it. You only write your own availability: it is stored under the trigram of the device (Settings, My profile). If the file of your week has become unreadable, the screen says so and nothing is written over it; “Start this week again, empty” replaces it, after a question, and the slots have to be entered again.

<a id="cpco-week"></a>**Week.** Who is available, and what is already assigned: the list of one day on a phone, the week as a table on a wide screen. A pilot is “free” when an “Available” or “Exercise” slot they declared leaves at least two hours without a mission. “Free only” keeps just those. Only the pilots who declared a slot or have a mission this week are shown. Touch a pilot to read the detail of their day; the chip of a mission opens its sheet.

<a id="cpco-day"></a>**One day, hour by hour.** On a wide screen, touch the head of a day in the Week: the day takes the place of the table, “‹ Week” brings it back. On a phone, touch “Hour by hour” under the title of the day. You see the missions, the standbys and the ferry flights at their hour, and in dashes what is left to assign. “To resolve” says what is not right yet: a pilot or an aircraft taken twice, a pilot who has declared nothing or is not free long enough, a ferry flight without a ferry pilot; the number is also under the head of each day. Nothing prevents the flight: each line opens the mission, where you decide. A flight whose take-off has passed has nothing left to resolve. A mission counts for two hours, its real length is not known.

<a id="cpco-together"></a>**Free together.** In the Week, the slots of at least two hours when several pilots are free at the same time: under the title of the day on a phone, at the head of the table on a wide screen. “At least 2 pilots” sets how many are needed, up to 8; the choice stays on this device. A controller in an exercise is counted apart. When the crew changes during the evening, the slot is cut; if less than two hours would be left, it is shown whole and two slots may overlap. Touch a slot to read everyone’s hours; “Assign on this slot…” leads to “To assign”, where “Assign…” then gives the form the time of the slot. “‹ Week” leads back to it.

<a id="cpco-assign"></a>**Assigning from the week.** In the detail of a pilot, “Assign to a mission…” offers the missions of the register, with a search: first those without a pilot, then the others, with the pilot who already has them. The chosen mission opens in Missions, the form “Assign this mission” already filled with the pilot, the day and, if a slot gives it, the time. Nothing is written until you touch “Assign”.

<a id="cpco-todo"></a>**To assign.** The missions of the register no pilot is assigned to. A mission whose pilot was withdrawn comes first, with who withdrew them and the planned take-off. “Assign…” opens the sheet of the mission on the form “Assign this mission”, at that take-off if it is still to come; as soon as a pilot is assigned, the mission leaves the list. An assigned mission whose take-off has passed does not come back. The assignments kept as drafts (“Keep as draft”, in the sheet of the mission) come first: “Drafts (4)”. They stay on this device, nobody else sees them. Each one says what is wrong before it is saved: a pilot or an aircraft taken twice, a pilot who has not declared being free, a ferry flight without a ferry pilot; nothing prevents you from going on. Touch one to change it, “Remove” takes it off, “Save (4)” writes them all at once, and a single “Undo” takes them back. One that could not be saved stays in the list, with the reason.

<a id="cpco-journal"></a>**Journal.** Who assigned, changed or withdrew which pilot, on which mission and at what time, the most recent first. Only the latest action of each assignment is shown: the file keeps the current state, not its history. The identifier of the mission opens its sheet.

## Good to know

- Availability and assignments are in the shared repository: every pilot of the airline can read them.
- The reason for an unavailability (“Holidays”, “Time off”, “Real-life activity”) written here stays on this device: the other pilots read “Unavailable”. On another of your devices, or after restoring a backup, you read “Unavailable” too.
- A pilot declared unavailable can still be assigned: the form says so, it prevents nothing.
- The device that signs an action is the trigram it declares (Settings, My profile): nothing checks it. The same goes for “My availability”.

<!-- fr: 3279af0c2b60 -->
