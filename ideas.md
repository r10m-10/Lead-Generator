# GENERAL IDEAS

1. A notes section where the user can jot down their notes for cold calling stratergies or study about a business or have their cold calling script ready to read from.

2. calling feature inside the website itself. Like teams or something, the employee can simply press on the call button to start their cold call. This feature will help with more stuff like call recording for user satisfacton or stuff like that. I dont know how this works but if a team can set its own phone number somehow and then call only from that as an agency then I could also do stuff like AI waiting ringtones on call backs and stuff like that.

3. Integrate AI for helping with cold calling stratergies, call records rating and stuff like that. Very useful.

4. Potential gamifying opportunities. I have already decided on the Daily quota for the employees but this daily quota can also be gamified with an employee leaderboard per team. Or have some kind of streaks or something.

5. already decided on a chatting feature like slack and stuff to better increase coordination between boss and employees.

6. we could also have a calender feature showing a daily target or montly target set by the boss for the employee or set by the employee himself.

7. another AI usage will be to feed all the completed call outcomes to the AI and evaluate them based on the future actions and then flag those specific leads to the boss. For example, If a user called a lead and the oucome was "user is interested", it is of the max importance to the boss to coordinate with the customer further and hence AI could analyze all the outcomes and give the boss actions as per priority.

8. Identified a problem with the scraper. Imagine if a user wants 10 leads for dentists in delhi, the user scrapes and the scraper only looks at the first 10 businesses even though there are 124 businesses. Next, the user wants leads for dentists in Delhi again the next day so the user scrapes again. Now, since the scraper does not know if this business already exists in the database, it will just give the same 10 businesses as before and all get marked as duplicate event though we have other 114 businesses. But, they will never be scraped because the search is linear and the scraper has no context of, this lead exists, leave it.

9. Implement Cascades later for deletion if endpoints get too messy.

10. need to normalize lead info fields in scrapers so that unnecessary changes are not made to similar fields.

11. need to remember to rate limit endpoints like login and password updation because they can be used infinitely to guess password.