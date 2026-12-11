/** The spoken-English practice prompts (plan 6.1: six task types, forty prompts). Coaching only: nothing is scored. */

export interface Prompt {
  show: string;
  /** Read aloud by the browser; the student hears it rather than reading it. */
  audio?: string;
}

export interface Task {
  name: string;
  check: string;
  prompts: Prompt[];
}

const read = (show: string): Prompt => ({ show });
const repeat = (audio: string): Prompt => ({ show: "Listen once, then repeat the sentence.", audio });
const retell = (audio: string): Prompt => ({ show: "Listen, then retell the story in your own words.", audio });

export const TASKS: Task[] = [
  {
    name: "Read aloud",
    check: "Play it back. Is every word clear, with a short pause at each full stop?",
    prompts: [
      "The campus library closes at six on Fridays. Please return borrowed equipment before then.",
      "Our team will share the first draft on Monday and collect comments until Wednesday.",
      "The bus to the main gate leaves every twenty minutes, except during the lunch hour.",
      "If your laptop is not charging, check the cable first and then restart the machine.",
      "Interviews begin at nine, so candidates should arrive with two copies of their resume.",
      "The new schedule gives each project group an extra half hour in the laboratory.",
      "Heavy rain delayed several trains this morning, but classes started on time.",
    ].map(read),
  },
  {
    name: "Repeat a sentence",
    check: "Compare the words and their order with the recording.",
    prompts: [
      "Please send the revised schedule before the meeting begins.",
      "The results will be posted on the notice board tomorrow.",
      "Could you tell me where the seminar hall is?",
      "We have not received the signed form from your department.",
      "She finished the report although the deadline had moved.",
      "The manager asked everyone to save their work often.",
      "I would like to change my appointment to Thursday afternoon.",
    ].map(repeat),
  },
  {
    name: "Short answer",
    check: "Did you answer in a few clear words, without repeating the whole question?",
    prompts: [
      "If a meeting starts at noon and lasts half an hour, when does it end?",
      "Which do you use to cut paper, a stapler or a pair of scissors?",
      "What do we call a person who designs buildings?",
      "How many days are there in two weeks?",
      "Where would you go to borrow a book?",
      "If today is Tuesday, what day was it yesterday?",
      "What do you call the money paid for travelling by bus?",
    ].map(read),
  },
  {
    name: "Build a sentence",
    check: "Does your sentence use every part, in an order that sounds natural?",
    prompts: [
      "after the workshop / the team / shared its notes",
      "before the exam / revised / my friend and I / the last chapter",
      "was moved / to Friday / the guest lecture",
      "because of the rain / indoors / the match / was played",
      "has been working / for two years / on this project / our senior",
      "the file / could you / by evening / send me",
      "than expected / took / the installation / much longer",
    ].map((parts) => read(`Make a sentence using these parts: ${parts}.`)),
  },
  {
    name: "Retell a story",
    check: "Did you include the problem, what the person did, and how it ended?",
    prompts: [
      "Asha missed the morning bus. She called her teammate, borrowed a bicycle and reached the lab before the demonstration.",
      "Ravi found that his slides would not open. He asked a classmate for an older copy, added the two new charts and presented on time.",
      "The college fest lost power just before the dance. The volunteers moved the stage outside and the show went on under the evening sky.",
      "Meera sent an email to the wrong group. She wrote a short apology, sent the right message and checked the address twice from then on.",
      "A shopkeeper noticed a student had left a wallet. He found the college card inside and walked to the hostel to return it.",
      "Joseph's code failed the night before submission. He undid the last change, found a missing check and fixed it before midnight.",
    ].map(retell),
  },
  {
    name: "Give an opinion",
    check: "Can a listener pick out your view, your reason and your example?",
    prompts: [
      "Would you prefer to study alone or with a group? Give a reason and an example.",
      "Should attendance be compulsory in college? Say why.",
      "Is it better to learn one skill deeply or several a little? Give an example.",
      "Would you choose working from home or from an office? Explain.",
      "Do mobile phones help or hurt study? Give your reason.",
      "Should every student take part in a team activity? Say what you think and why.",
    ].map(read),
  },
];
