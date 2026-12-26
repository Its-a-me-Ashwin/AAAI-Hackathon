"""Self-contained fictional exercises. Each claim can be checked against its brief."""
from typing import NamedTuple


class Story(NamedTuple):
    topic: str
    brief: str
    supported: str
    misleading: str
    explanation: str


DECK = [
    Story("City life",
          "A city added bike lanes in April. In May, counters recorded 30% more bike trips than in March. The weather also got warmer.",
          "Bike trips rose 30% between March and May, but the counts alone cannot tell us why.",
          "The new bike lanes caused a 30% increase in cycling between March and May.",
          "The counts show a change over time. Warmer weather could also have brought more riders out. We cannot isolate the effect of the lanes."),
    Story("Technology",
          "A lab ran the same video on two fully charged phones. Model A lasted 10 hours and model B lasted 12 hours.",
          "Model B lasted 20% longer than model A in the video test.",
          "Model A lasted 20% less time than model B in the video test.",
          "The two-hour gap is 20% of A’s 10 hours, but only about 17% of B’s 12 hours. Switching the reference phone changes the percentage."),
    Story("Culture",
          "The library asked 80 visitors at its Saturday book club about opening earlier. Of those, 60 said yes.",
          "Three quarters of the book club visitors surveyed supported earlier opening hours.",
          "Three quarters of all library users want the building to open earlier.",
          "The sample only covers Saturday book club visitors. People who use the library at other times could have different preferences."),
    Story("Space",
          "A telescope team flagged 20 possible planets. Follow-up observations confirmed five and ruled out two. The rest are still under review.",
          "Thirteen of the original signals are still waiting for a verdict.",
          "The telescope has discovered 18 planets after two false alarms were removed.",
          "Only five are confirmed. Removing two false alarms leaves 13 unresolved signals alongside those five planets."),
    Story("Sports",
          "A club won 4 of its first 10 games and 6 of its next 10 games. Both sets included home and away matches.",
          "The team’s win rate rose by 20 percentage points between the two sets of games.",
          "The team’s win rate increased by 20% relative to its earlier rate.",
          "The win rate rose from 40% to 60%. That is 20 percentage points, or a relative increase of 20 divided by 40, which is 50%."),
    Story("Environment",
          "A park counted 120 nests last spring and 150 this spring. This year the survey included a newly opened section of woodland.",
          "Surveyors counted 30 more nests this year across a larger area.",
          "Nest density in the park increased by a quarter in one year.",
          "A bigger search area can produce a larger count even at the same density. We need the area covered in each survey to compare nests per hectare."),
    Story("Design",
          "In a test of two checkout screens, 42 of 50 people completed a purchase on the first screen and 45 of 50 on the second.",
          "The second screen had three more completed purchases in this test.",
          "Every customer would find the second checkout screen easier to use.",
          "The test counted completed purchases. It did not ask about ease of use, and a group result cannot establish what every customer prefers."),
    Story("Travel",
          "A rail operator says the express takes 40 minutes. The local train takes an hour. Both times exclude the wait at the station.",
          "The express cuts 20 minutes from the scheduled ride.",
          "Taking the express always gets a passenger to their destination 20 minutes sooner.",
          "The timetable measures time on board. A longer wait for the express could erase the saving."),
    Story("Food",
          "A bakery sold 100 loaves at $4 each on Monday. On Tuesday it sold 90 loaves at $5 each. Costs were not reported.",
          "The bakery took in $50 more from bread on Tuesday than on Monday.",
          "The bakery made $50 more in profit from bread on Tuesday.",
          "Revenue rose from $400 to $450. Profit also depends on costs, which the bakery did not report."),
    Story("Music",
          "A local band released five songs. Their first-week play counts were 100, 100, 100, 100 and 4,600.",
          "The mean was 1,000 plays per song, even though four songs had 100 plays each.",
          "At least half of the songs reached 1,000 plays in the first week.",
          "The hit single pushes the mean to 1,000. Only one song actually reached that many plays. The middle value is 100."),
    Story("Science",
          "Researchers grew 12 plants under blue lights and 12 under white lights. The blue group also got twice as much water and grew taller.",
          "The taller plants received both blue light and more water.",
          "Changing the light to blue was enough to make the plants grow taller.",
          "Light and water changed together. To isolate the effect of light, the researchers would need to hold the water supply constant."),
    Story("Education",
          "A school offered optional tutoring. Students who chose tutoring averaged 85 on a final exam. The other students averaged 78. No earlier scores were available.",
          "Students who attended tutoring scored seven points higher on average on the final.",
          "Tutoring raised participants’ exam scores by seven points on average.",
          "The comparison is between two groups on one exam. Without starting scores or a controlled comparison, the gap cannot be attributed to tutoring."),
]
