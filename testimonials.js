/* Participant testimonials: one record per person, with per-page excerpts under
   `contexts`. Only `approved: true` entries are rendered. Quotation marks are
   added at render time, so store the text without them. Keep the full text in
   the participant's own words. */

window.BREATH_RESET_TESTIMONIALS = [
  {
    id: "corinna",
    name: "Corinna",
    offering: "Six-week breathwork program",
    link: "program.html",
    approved: true,
    photo: null,
    featured: "Breathwork meets you where you are on any given day.",
    excerpts: [
      "Somewhere I had started to just naturally integrate it into my life, not as something for which to set aside time, but just during the natural course of the day."
    ],
    full: [
      "I had no idea what to expect of a 6 week breathwork course. I am one of those science nerdy corporate warrior types who sleeps little and works like her life actually depends on it.",
      "So I find myself at a breathwork course where I have to lay down and focus on instructions from the facilitator, Suraj.",
      "My control freakish nature is rattled.",
      "However, my uncertainties were soon set aside once I had sat down with Suraj and he explained the purpose of the breathwork course, the science and what the practice of breathwork is. Suraj has an energy and a calmness operating at the same time, which is so helpful as he guides through the various activities (sometimes with the most fabulous playlist).",
      "Weeks 1–3 were intense with lots of information and activities which you can elect to do between sessions – I left each week strolling down the street with a smile on my face, and welcoming a restful nights sleep.",
      "Let’s face it, I was not great at consistency on the homework, but in Week 4 I found myself at my desk practicing a technique, and then again walking down the street… somewhere I had started to just naturally integrate it into my life, not as something for which to set aside time, but just during the natural course of the day, and just as everyday is different and I have different needs and thoughts each day, so the various activities found a place where needed. Breathwork meets you where you are on any given day.",
      "I am no hippydippychikky, but I am a convert. For me, I found I learned not to rush through, and to just be where I was and sit and ground myself for a few mins. Our world is so hectic and noisy, the need to be busy has consumed us. Great thinkers of the past had time to just sit and be silent, and from the silence came clarity and purpose. Maybe it’s time to be less purposelessly noisy and hear the still small voice of our breath."
    ],
    contexts: {
      program: {
        eyebrow: "A participant’s experience",
        offering: "Six-week pilot program",
        featured: "I am one of those science nerdy corporate warrior types who sleeps little and works like her life actually depends on it.",
        excerpts: [
          "My uncertainties were soon set aside once I had sat down with Suraj and he explained the purpose of the breathwork course, the science and what the practice of breathwork is.",
          "In Week 4 I found myself at my desk practicing a technique, and then again walking down the street…",
          "Somewhere I had started to just naturally integrate it into my life, not as something for which to set aside time, but just during the natural course of the day."
        ],
        closing: "Breathwork meets you where you are on any given day.",
        expandLabel: "Read her full experience"
      }
    }
  },
  {
    id: "arthur",
    name: "Arthur",
    offering: "The Year End Reset",
    link: "breathe-with-me.html#year-end-reset-recap",
    approved: true,
    photo: null,
    featured: "I felt very calm, relaxed, and grateful, enabling me to reflect and have some beautiful downloads.",
    excerpts: ["It was a wonderful session."],
    full: null,
    contexts: {
      yearEndReset: {
        eyebrow: "Reflections from The Year End Reset",
        excerpts: [
          "It was a wonderful session.",
          "Thank you so much for holding the space. I really, really appreciate it."
        ]
      }
    }
  },
  {
    id: "bakari",
    name: "Bakari",
    offering: "The Inner Exhale",
    link: "breathe-with-me.html#inner-exhale",
    approved: true,
    photo: null,
    featured: "This workshop gave me so much peace through presence.",
    excerpts: ["It’s emotional, powerful, and uplifting."],
    full: null
  },
  {
    id: "matthieu",
    name: "Matthieu",
    offering: "The Inner Exhale",
    link: "breathe-with-me.html#inner-exhale",
    approved: true,
    photo: null,
    featured: "I gradually felt a profound sense of presence, warmth, and clarity.",
    excerpts: [
      "More unexpectedly, I reconnected with the immense love I have for myself, and realised how often I forget to offer myself that same love."
    ],
    full: [
      "I joined Suraj and Bianca’s breathwork workshop with a friend, knowing very little about them or breathwork itself. Having practiced yoga and freediving for years, I was familiar with meditative states, but this experience was unlike anything I had encountered before.",
      "Through the ceremony and guided breathing, I gradually felt a profound sense of presence, warmth, and clarity. More unexpectedly, I reconnected with the immense love I have for myself, and realised how often I forget to offer myself that same love. At the peak of the experience, I reached an almost transcendental state, where different pieces of my life seemed to fall into place. I came out feeling, in some ways, reborn.",
      "I’m deeply grateful to Suraj and Bianca for creating such a beautiful space, and to my friend Bakari for inviting me along. If you’re introspective, open-minded, and curious about exploring yourself a little more deeply, I genuinely encourage you to give it a try."
    ],
    contexts: {
      innerExhale: {
        eyebrow: "Reflections from The Inner Exhale",
        featured: "This experience was unlike anything I had encountered before.",
        excerpts: [
          "Through the ceremony and guided breathing, I gradually felt a profound sense of presence, warmth, and clarity. More unexpectedly, I reconnected with the immense love I have for myself, and realised how often I forget to offer myself that same love."
        ],
        closing: "I’m deeply grateful to Suraj and Bianca for creating such a beautiful space.",
        expandLabel: "Read the full experience"
      }
    }
  }
];
