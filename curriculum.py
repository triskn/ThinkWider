"""English lesson cards. Keep the key, hints and delayed cases on the server."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    title: str
    prompt: str
    options: tuple[str, str, str]
    answer: int
    hint: str
    headline: str
    explanation: str
    alternate: str
    art: str
    demo: dict | None = None


SOURCES = {
    "rates": {
        "title": "CDC Field Epidemiology Manual · Counts and rates",
        "url": "https://www.cdc.gov/field-epi-manual/php/chapters/describing-epi-data.html",
        "note": "To compare shares, divide each count by the size of the group it came from. "
                "To count how many problems a fix would prevent, use the number it would change. "
                "The lesson examples are fictional.",
    },
    "sampling": {
        "title": "MIT · Foundations of Computer Vision, section 20.6",
        "url": "https://visionbook.mit.edu/sampling_and_aliasing.html",
        "note": "A camera captures moments. When the gaps between frames are too long to track "
                "a repeating motion, it can look slower, still or even reversed. This is temporal aliasing. "
                "The lesson examples are fictional.",
    },
}


def _frames(quarter_seconds, label, summary):
    # Model a single dot moving clockwise at one turn per second, starting at the top.
    positions = ("top", "right", "bottom", "left")
    ticks = [quarter_seconds * i for i in range(4)]
    return {
        "label": label,
        "frames": [{"seconds": t / 4, "angle": 90 * (t % 4), "position": positions[t % 4]}
                   for t in ticks],
        "summary": summary,
    }


SAMPLING = {
    "first": Item(
        "A camera takes four snapshots of a wheel, one second apart. Its yellow dot is at the top every time.",
        "Was the wheel turning?",
        ("It must have been still", "The photos alone can’t tell us", "It made exactly one turn per second"),
        1,
        "Where would the dot be after a full turn?",
        "A full turn can look like no turn.",
        "A stopped wheel fits all four photos. So does a wheel that turns once between shots. "
        "The dot returns to the top just as the camera clicks.",
        "Think of a clock’s second hand. Look once a minute and you’ll keep seeing it in the same place.",
        "wheel",
        demo={
            "title": "Change the time gap",
            "intro": "The wheel makes one clockwise turn each second. Follow the yellow dot across four photos.",
            "choices": [
                _frames(4, "1 s", "One full turn between photos puts the dot back at the top. Try a shorter gap."),
                _frames(1, "¼ s", "The dot moves a quarter turn clockwise from one photo to the next."),
                _frames(3, "¾ s", "The dot goes three quarters clockwise. The shorter path looks like a quarter turn backward."),
            ],
        },
    ),
    "compare": Item(
        "A slower wheel turns clockwise at a steady pace. One turn takes 2 seconds. The dot starts at the top.",
        "Where is the dot half a second later?",
        ("On the right", "At the bottom", "Back at the top"),
        0,
        "How many half-second gaps fit in 2 seconds?",
        "The dot reaches the right side.",
        "Half a second is a quarter of the 2 seconds needed for one turn. A quarter turn clockwise takes the dot from the top to the right.",
        "Picture a clock. Start at 12 and move one quarter of the way around the dial to 3.",
        "wheel",
    ),
    "basic": Item(
        "A garden light repeats a four-second cycle. It’s on for two seconds, then off for two. A camera catches it lit.",
        "Which gap guarantees another lit photo?",
        ("1 second", "2 seconds", "4 seconds"),
        2,
        "Which gap brings you back to the same point in the cycle?",
        "Four seconds repeats the first shot.",
        "A full cycle brings the light back to the same state. After two seconds it would be off. After one it could be on or off.",
        "If the first shot comes just before the light goes dark, a one-second wait misses the light. A four-second wait always works.",
        "light",
    ),
    "advanced": Item(
        "Two photos show a dial’s dot first at the top and then on the left. You don’t know its speed or direction.",
        "Which motion could connect the photos?",
        ("Only a quarter turn counterclockwise", "Either direction is possible", "Only three quarters clockwise"),
        1,
        "Trace both paths along the rim, starting at the top.",
        "Both paths end on the left.",
        "A quarter turn counterclockwise and three quarters clockwise both take the dot from 12 to 9. The two photos can’t settle the direction.",
        "The shorter route looks natural, but the camera could have missed a longer trip through 3 and 6.",
        "dial",
    ),
    "basic1": Item(
        "A fountain fires at 0, 10 and 20 seconds. Each jet lasts one second. A camera shoots at 5, 15 and 25 seconds.",
        "How many photos show a jet?",
        ("None", "One", "All three"),
        0,
        "Pair each launch with the next photo.",
        "Every photo falls in a pause.",
        "The camera always clicks five seconds after a launch. Each jet has already ended.",
        "Move the first shot to 0 seconds and keep the ten-second gap. All three photos would show water.",
        "fountain",
    ),
    "basic2": Item(
        "A sign shows a sun for 3 seconds, then a moon for 3 seconds, repeating. Your first photo catches the sun just as it appears.",
        "When should you take a photo of the moon?",
        ("2 seconds later", "4 seconds later", "7 seconds later"),
        1,
        "Which picture is on the sign between seconds 3 and 6?",
        "The moon is up at 4 seconds.",
        "At 2 seconds the sun is still on the sign. At 4 seconds you’re one second into the moon’s turn. At 7 seconds the sun is back.",
        "Sketch a row of six boxes. The sun fills the first three, the moon the next three, then the pattern starts over.",
        "sign",
    ),
    "advanced1": Item(
        "A turntable can only spin clockwise. Between two photos it turns less than one full turn. Its only sticker is at the top in both.",
        "How far did it turn between photos?",
        ("Half a turn", "One full turn", "It didn’t turn"),
        2,
        "What’s the shortest clockwise trip from the top back to the top?",
        "Here you can rule out motion.",
        "A moving sticker needs at least one full turn to return to the top in the same direction. The turntable couldn’t go that far.",
        "Without the limit, a full turn would fit. Without the direction rule, the sticker could go partway and come back.",
        "dial",
    ),
    "advanced2": Item(
        "A steady light and a blinking light both look lit in photos taken every 6 seconds. The blinking one is on for 3 seconds, off for 3.",
        "Which extra shot tells them apart?",
        ("3 seconds after a photo", "6 seconds after a photo", "12 seconds after a photo"),
        0,
        "Which wait covers half a blink cycle?",
        "Take a shot halfway between photos.",
        "After 3 seconds the blinking light has switched off. The steady one stays on. Waiting 6 or 12 seconds repeats the original view.",
        "To test two explanations, choose a time when they predict different pictures.",
        "light",
    ),
}


# Target the most informative mistake in the first follow-up. These are alternatives to
# the default one-day check, never additional tasks or last-minute practice material.
EARLY_FOCUS = {
    "rates": {
        "rate": Item(
            "On Tuesday, 18 of 300 letters went to the wrong address. On Wednesday, 10 of 100 did.",
            "Which day had the higher share of mistakes?",
            ("Tuesday", "The shares were the same", "Wednesday"),
            2,
            "Compare mistakes per 100 letters.",
            "Wednesday had the higher share.",
            "Tuesday averaged 6 mistakes per 100 letters. Wednesday had 10 per 100.",
            "Imagine both days had 300 letters. At Wednesday’s rate, you’d expect 30 mistakes next to Tuesday’s 18.",
            "mail",
        ),
        "count": Item(
            "A crew can fix half the broken lights in one park. Maple has 16 broken lights out of 200. Oak has 10 out of 50.",
            "Where would the change restore more lights?",
            ("Maple", "Oak", "Both would restore the same number"),
            0,
            "Take half the number of broken lights at each park.",
            "Maple would get 8 lights back.",
            "Half of Maple’s 16 is 8. Half of Oak’s 10 is 5. The change restores three more lights at Maple.",
            "Oak has a higher share of broken lights, 20% versus 8%. Maple has more lights to fix.",
            "light",
        ),
    },
    "sampling": {
        "compare": Item(
            "A pointer starts at 12 on a clock face. It takes 40 seconds to go around once, moving clockwise at a steady speed.",
            "Where will it point after 30 seconds?",
            ("At 9", "At 6", "At 3"),
            0,
            "Split the 40 seconds into four equal parts.",
            "It reaches 9 after three quarters of a turn.",
            "Each quarter turn takes 10 seconds. The pointer reaches 3, then 6, then 9.",
            "Only 10 seconds remain before the pointer returns to the top. That puts it one quarter turn short of 12.",
            "dial",
        ),
        "basic": Item(
            "A rotating display turns once every 8 seconds at a steady speed. The front panel faces you now.",
            "When will you first see the opposite panel face you?",
            ("After 2 seconds", "After 4 seconds", "After 8 seconds"),
            1,
            "What fraction of a turn brings the back to the front?",
            "Half a turn takes 4 seconds.",
            "The back comes to the front halfway through the 8-second cycle. After 8 seconds you’d see the original panel again.",
            "A quarter turn shows a side panel after 2 seconds. Wait another 2 seconds to see the back.",
            "sign",
        ),
        "advanced": Item(
            "A dial might be stuck, or it might turn steadily once every 10 seconds. Photos 10 seconds apart always show the dot at the top.",
            "Which extra photo would settle it?",
            ("Another 10 seconds later", "Another 20 seconds later", "Another 5 seconds later"),
            2,
            "Pick a time when the two explanations put the dot in different places.",
            "Check after 5 seconds.",
            "A turning dial puts the dot at the bottom after half a turn. A stuck dial keeps it at the top. Both look alike after 10 or 20 seconds.",
            "A photo halfway through the cycle tells you more than a hundred photos taken once per cycle.",
            "dial",
        ),
    },
}


# The early slots are alternatives. Keep each later case out of practice and earlier feedback.
REVIEWS = {
    "rates": {
        1: Item(
            "The Monday newsletter got 60 clicks. Friday’s got 40.",
            "What else do you need to compare clicks per delivered email?",
            ("How many emails arrived each day", "The two subject lines", "Total clicks across both days"),
            0,
            "Think about how many chances each newsletter had to get a click.",
            "Check deliveries for each day.",
            "Divide Monday’s clicks by Monday’s deliveries and do the same for Friday. Knowing the two click counts alone leaves both shares open.",
            "Imagine 600 deliveries on Monday and 200 on Friday. That’s 10 clicks per 100 emails on Monday and 20 on Friday.",
            "mail",
        ),
        3: Item(
            "At the lake, 24 of 400 bikes need repair. Downtown, 15 of 100 do. One team can fix every broken bike at one site.",
            "Where can the team fix more bikes?",
            ("Downtown", "It’s a tie", "At the lake"),
            2,
            "The team wants to return the most bikes to service.",
            "The lake has 24 bikes to fix.",
            "The team can fix 24 at the lake or 15 downtown. Downtown has a larger share out of service, but the lake has nine more repairs to do.",
            "Write one work order per broken bike. Which pile has more work orders?",
            "wheel",
        ),
        7: Item(
            "A workshop found 12 faulty parts on the afternoon shift and 8 on the morning shift.",
            "Which record lets you compare the share of faulty parts?",
            ("Hours worked on each shift", "Parts produced on each shift", "Parts produced across both shifts"),
            1,
            "Each faulty part came from one shift’s output.",
            "Check each shift’s output.",
            "Divide 12 by the afternoon output and 8 by the morning output. A combined total loses the split you need.",
            "If the shifts produced 600 and 200 parts respectively, 12 out of 600 is 2%, while 8 out of 200 is 4%.",
            "dial",
        ),
        14: Item(
            "A delivery app recorded 9 late orders out of 150 in June. July had 15 late orders out of 250.",
            "How did the late share change?",
            ("It rose", "It fell", "It stayed the same"),
            2,
            "Find the late count per 50 orders in each month.",
            "Both months had 6% late orders.",
            "June had 9 late orders in three groups of 50. July had 15 in five groups of 50. That’s 3 per 50 in each month.",
            "For each batch of 100 orders, both months averaged six late deliveries.",
            "mail",
        ),
        30: Item(
            "Two lamp models are on sale. Of 500 desk lamps, 20 flicker. Of 100 floor lamps, 8 flicker. A fix halves faults for one model.",
            "Which has the higher fault rate, and which fix saves more lamps?",
            ("Higher rate on floor lamps, fix desk lamps", "Higher rate on desk lamps, fix floor lamps",
             "Higher rate on floor lamps, fix floor lamps"),
            0,
            "First compare percentages. Then count the faults each fix prevents.",
            "Floor lamps fail more often. Fixing desk lamps saves more.",
            "The fault rates are 8% for floor lamps and 4% for desk lamps. The fix saves 10 desk lamps or 4 floor lamps.",
            "A shopper choosing one lamp cares about risk. A repair team trying to save the most lamps counts how many it can fix.",
            "light",
        ),
    },
    "sampling": {
        1: Item(
            "A display flashes for one second at the start of every minute. You check it at 20 seconds past each minute.",
            "What will you see at those checks?",
            ("A flash every time", "A dark display every time", "A flash every third check"),
            1,
            "Where does the 20-second mark fall in each minute?",
            "The checks miss every flash.",
            "Each flash ends at the one-second mark. Each check falls 19 seconds later, even if you watch for hours.",
            "A check half a second after the minute starts would catch the flash. The timing of the check matters.",
            "sign",
        ),
        3: Item(
            "A digital counter can only go up or stay put. It can’t reset or wrap around. Two photos an hour apart both show 48.",
            "Could it have shown 49 between photos?",
            ("No, it could never get back to 48", "Yes, a photo could miss the change", "Only if it changed very quickly"),
            0,
            "If it reached 49, how would it return to 48?",
            "The counter had to stay at 48.",
            "After reaching 49 the counter could only show 49 or higher. The last photo rules that out.",
            "A display that cycles can return to the same reading. This counter can’t go backward or start over.",
            "dial",
        ),
        7: Item(
            "A greenhouse sensor takes one instant reading each hour. From noon through 4 pm, every reading was 22°C.",
            "Which claim do those readings support?",
            ("It stayed at 22°C all afternoon", "It definitely rose above 22°C", "A brief rise could have gone unseen"),
            2,
            "What would the sensor log if the room warmed up and cooled down within 15 minutes?",
            "There’s room for a change between readings.",
            "The sensor recorded 22°C at the hour marks. A temperature rise from 1:10 to 1:25 would leave no trace in those readings.",
            "A flat temperature and a short rise both fit the log. A continuous record of the highest temperature could distinguish them.",
            "sensor",
        ),
        14: Item(
            "A shop records its longest checkout line each hour. Its counter tracks every change and reports a maximum of 4 people in the last hour.",
            "Could a line of 8 have gone unreported that hour?",
            ("No, the maximum would be at least 8", "Yes, if it lasted less than a minute", "Yes, if it happened between reports"),
            0,
            "What does each hourly report summarize?",
            "The counter keeps the peak.",
            "It watches the line throughout the hour. Even a brief line of 8 would make the reported maximum at least 8.",
            "A single headcount at closing time could miss a rush. The highest headcount over the whole hour includes it.",
            "sign",
        ),
        30: Item(
            "A pump runs for exactly 5 minutes in each 20-minute cycle. A check every 20 minutes always finds it off.",
            "Which record gives the total running time over a day?",
            ("A second check every 40 minutes", "A timer that adds up all the time on", "A photo at midnight"),
            1,
            "Which record keeps track of what happens between checks?",
            "Use the running-time counter.",
            "A timer accumulates every minute the pump runs. Spot checks at the same point in each cycle can miss every run.",
            "There are three full cycles an hour. At five minutes per cycle, the timer should record 15 minutes per hour, or 6 hours in a day.",
            "sensor",
        ),
    },
}

# A supported or unsuccessful one-week attempt offers a separate, unscored
# example. Its two-week follow-up checks the same boundary with more structure.
REINFORCEMENT = {
    "rates": Item(
        "Two teams found 5 damaged parcels each. One checked 50 parcels. The other checked 100.",
        "Which team found a higher damaged share?",
        ("The team that checked 50", "The team that checked 100", "The shares were equal"),
        0,
        "Imagine the first team checked another 50 at the same rate.",
        "Five makes up more of a smaller group.",
        "The first team found damage in 5 of 50 parcels, or 10%. The second found 5 of 100, or 5%.",
        "Keep the number of damaged parcels fixed. Doubling the group size cuts the share in half.",
        "mail",
    ),
    "sampling": Item(
        "A guard checks a lamp at 8:00 and 8:10. It is off both times. It can switch on and off in a minute.",
        "What can the guard rule out?",
        ("It was on from 8:03 to 8:05", "It was on for the entire ten minutes", "It stayed off throughout"),
        1,
        "Which claim clashes with a reading at 8:00?",
        "Being on throughout would include both checks.",
        "Both readings show the lamp off. It could have stayed off, or it could have lit up between checks.",
        "A lamp that is on for all ten minutes would also be on at the first check.",
        "light",
    ),
}
GUIDED_BOUNDARY = {
    "rates": Item(
        "A box of 20 pens has 2 faulty pens. A box of 100 has 10. You’ll draw one pen at random from the box you choose.",
        "Which box gives you a lower chance of drawing a faulty pen?",
        ("The box of 20", "The box of 100", "Both give the same chance"),
        2,
        "How many faulty pens are there per ten in each box?",
        "Each box has one faulty pen per ten.",
        "Two out of 20 is 10%. Ten out of 100 is also 10%. The larger count goes with a larger box.",
        "Put five copies of the smaller box together. That makes 100 pens with 10 faulty ones.",
        "mail",
    ),
    "sampling": Item(
        "A freezer display reads −18°C now. Its second display shows the warmest temperature since midnight, updated continuously.",
        "Which display could tell you whether it reached −10°C or warmer earlier today?",
        ("The current reading", "The warmest reading", "Neither display"),
        1,
        "Which number keeps a record after the freezer cools again?",
        "The warmest reading keeps the peak.",
        "A brief rise can disappear from the current reading. The continuous maximum still includes it.",
        "If the freezer reached −9°C and cooled again, the first display would say −18°C and the second at least −9°C.",
        "sensor",
    ),
}
