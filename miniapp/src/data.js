export const mockQuestions = [
  {
    id: "q001",
    region: "all",
    category: "A_новичкам",
    question: "Что такое Випассана?",
    answer: "Випассана — одна из древнейших техник медитации, возникшая в Индии более 2500 лет назад. Слово означает «видеть реальность такой, какая она есть». Это процесс самоочищения через самонаблюдение. Техника не связана ни с какой религией или сектой, менять веру не требуется.",
    source: "https://ru.dhamma.org/ru/o-meditacii-vipassana/voprosy-i-otvety/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q002",
    region: "all",
    category: "A_новичкам",
    question: "Сколько длится курс и почему именно столько?",
    answer: "Курс длится 10 дней — это минимум, за который человек успевает освоить основы техники. Более короткие варианты (7 дней и меньше) не дают достаточно времени для успокоения ума.",
    source: "https://ru.dhamma.org/ru/o-meditacii-vipassana/voprosy-i-otvety/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q003",
    region: "all",
    category: "A_новичкам",
    question: "Нужен ли опыт медитации?",
    answer: "Нет. Никакого предыдущего опыта медитации не требуется.",
    source: "https://ru.dhamma.org/ru/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q004",
    region: "all",
    category: "A_новичкам",
    question: "Сколько стоит участие?",
    answer: "Участие бесплатное. Плата не берётся даже за питание и проживание. Курсы существуют только на добровольные пожертвования тех, кто уже прошёл курс. Учителя и организаторы работают безвозмездно.",
    source: "https://ru.dhamma.org/ru/kursy/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q005",
    region: "all",
    category: "A_новичкам",
    question: "Как проходит день на курсе?",
    answer: "Подъём в 4:00 по гонгу, отбой в 21:00. Всего около 10 часов медитации в день, с перерывами на отдых и приём пищи. Ежедневно в 19:00 — запись лекции С.Н. Гоенки.",
    source: "https://ru.dhamma.org/ru/o-meditacii-vipassana/voprosy-i-otvety/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q006",
    region: "all",
    category: "B_регистрация",
    question: "Как зарегистрироваться на курс?",
    answer: "Регистрация через официальный сайт ru.dhamma.org в разделе «Курсы». Нужно выбрать подходящую дату и место, заполнить анкету и ждать подтверждения.",
    source: "https://ru.dhamma.org/ru/kursy/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q007",
    region: "all",
    category: "B_регистрация",
    question: "Есть ли список ожидания?",
    answer: "Да, если курс заполнен — попадаете в список ожидания. Места часто освобождаются за 1-2 недели до старта. Организатор свяжется, если место появится.",
    source: "https://ru.dhamma.org/ru/kursy/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q008",
    region: "all",
    category: "C_тишина",
    question: "Что такое благородная тишина?",
    answer: "Полное отсутствие вербального и невербального общения: не разговариваем, не пишем записки, не жестикулируем, не смотрим в глаза. Это создаёт условия для глубокой работы ума.",
    source: "https://ru.dhamma.org/ru/o-meditacii-vipassana/voprosy-i-otvety/",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q009",
    region: "ekaterinburg",
    category: "D_региональное",
    question: "Когда следующий курс в Екатеринбурге?",
    answer: "Следующий курс в Екатеринбурге: 15-25 декабря 2026. Регистрация откроется за 2 месяца. Следите за анонсами в телеграм-канале @vipassana_ekb.",
    source: "regional",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  },
  {
    id: "q010",
    region: "tyumen",
    category: "D_региональное",
    question: "Где проходят курсы в Тюмени?",
    answer: "Курсы в Тюмени проходят на базе санатория «Саян» (30 км от города). Трансфер организуется от организаторов.",
    source: "regional",
    approval: "official",
    needs_organizer: false,
    updated: "2026-11-19"
  }
]

export const mockRegions = {
  regions: [
    {
      slug: "ekaterinburg",
      name: "Екатеринбург",
      courses: { dates: "15-25 декабря 2026", note: "Регистрация открывается 15 октября" },
      community: { telegram: "https://t.me/vipassana_ekb" },
      organizer_contact: { note: "Организатор: Мария, +7 9XX XXX XX XX" }
    },
    {
      slug: "tyumen",
      name: "Тюмень",
      courses: { dates: "20-30 января 2027", note: "Место: санаторий «Саян»" },
      community: { telegram: "https://t.me/vipassana_tmn" },
      organizer_contact: { note: "Организатор: Андрей, +7 9XX XXX XX XX" }
    },
    {
      slug: "chelyabinsk",
      name: "Челябинск",
      courses: { dates: "В планировании", note: "Ожидается весна 2027" },
      community: { telegram: "https://t.me/vipassana_chel" },
      organizer_contact: { note: "Организатор: Елена, +7 9XX XXX XX XX" }
    }
  ]
}

export const mockStats = {
  totalQuestions: 26,
  byCategory: {
    "A_новичкам": 12,
    "B_регистрация": 4,
    "C_тишина": 3,
    "D_региональное": 5,
    "E_здоровье": 2
  },
  byApproval: {
    "official": 20,
    "needs_approval": 4,
    "none": 2
  },
  byRegion: {
    "all": 16,
    "ekaterinburg": 4,
    "tyumen": 3,
    "chelyabinsk": 3
  },
  recentUpdates: [
    { id: "q026", question: "Можно ли приносить свои подушки?", date: "2026-11-20", approval: "needs_approval" },
    { id: "q025", question: "Есть ли веганское питание?", date: "2026-11-19", approval: "official" }
  ]
}
