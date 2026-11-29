# Pilot settings (step E8)

Chosen by Charlie on 2026-11-29. Claude drafted the list and Charlie accepted it unchanged.

These are the ten settings for the pilot families that remain after the two `dev_pair` families (the reading room and the film screening). Each row gives the situation, the event being forecast, and the speaker the question asks about. People and places are invented.

Rows 1 to 5 have one speaker and are intended for tier A. Rows 6 to 10 have a second speaker and are intended for tier B. With the two `dev_pair` families this gives six families in each tier.

| # | Situation | Event | Speaker | Second speaker | Intended tier |
| --- | --- | --- | --- | --- | --- |
| 1 | Garage repair | The replacement part arrives by Thursday | Tomas, mechanic | | A |
| 2 | School sports day | The event goes ahead on Saturday | Ms. Okafor, head teacher | | A |
| 3 | Ferry crossing | The 9 a.m. ferry sails on time | Ravi, harbour clerk | | A |
| 4 | Bakery order | The wedding cake is finished by Friday evening | Lena, baker | | A |
| 5 | Office move | The internet is connected by Monday morning | Priya, office manager | | A |
| 6 | Vet visit | The dog needs no further operation | Dr. Hale, vet | Sam, owner | B |
| 7 | Amateur football | The home team wins Sunday's match | Coach Bryn | Ade, assistant | B |
| 8 | Roof repair | The work is finished before the rain on Wednesday | Marta, roofer | Joel, homeowner | B |
| 9 | Village election | The bypass proposal passes at Tuesday's vote | Councillor Wren | Dita, clerk | B |
| 10 | Software release | The update ships by the end of the month | Noor, team lead | Felix, tester | B |

## For Codex (step E9)

- Write the records outside the checkout and follow the same procedure as `dev_pair`: items-only export with a committed digest, then labels from Charlie and a blind Claude subagent, then the reveal.
- Balance upward and downward revisions across the ten families.
- Tier B structures should vary across rows 6 to 10. The plan lists a second speaker, a related but different event, odds wording, a revision stated relative to an earlier figure, and a withdrawn revision. `dev_pair` already uses the second speaker with a withdrawn revision.
- Charlie wrote "seems too easy" after labelling the truth templates. Charlie has not asked for a change to the six-and-six split. Make the tier B families hard enough that tracking the structure is required to answer, and say in the E9 commit message which structure each family uses.
- E9 starts after gate G1.
