/* ------------------------------------------------------------------ */
/*  КОДЕКС РОЯ — данные бестиария. Партия 01.                          */
/*  Каждый лист нарезается по равномерной сетке: frameW = sheetW / n   */
/* ------------------------------------------------------------------ */

export interface RowCfg {
  src: string;
  w: number; // natural width of sheet
  h: number; // natural height of sheet
  y: number; // top of the row in px
  rh: number; // row height in px
  count: number; // frames in the row
}

export interface StateDef {
  key: string;
  label: string;
  short: string;
  frames: number[];
  subs: string[];
  telegraph?: boolean;
}

export interface EnemyDef {
  id: string;
  num: string;
  name: string;
  latin: string;
  role: string;
  threat: number; // 1..5
  hp: number;
  spd: number;
  dmg: number;
  accent: string;
  desc: string;
  traits: string[];
  row: RowCfg;
  states: StateDef[];
  icon: number; // index in icons.png grid (row-major, 6 cols)
  boss?: boolean;
  attacks?: { name: string; desc: string }[];
}

const WALK_SUBS = ["контакт правой", "проход · корпус +1px", "контакт левой", "проход · корпус +1px"];

export const ENEMIES: EnemyDef[] = [
  {
    id: "zombie",
    num: "01",
    name: "Роевой",
    latin: "SWARMLING",
    role: "толпа",
    threat: 1,
    hp: 2,
    spd: 2,
    dmg: 2,
    accent: "#9a8f6a",
    desc: "Медленная толпа. Сутулая фигура, руки вытянуты вперёд, рваная одежда, ползучая походка. Опасен числом, а не умением.",
    traits: ["лист 64×64", "ползучая походка", "рваная одежда"],
    row: { src: "sprites/sheet-01.png", w: 2103, h: 748, y: 20, rh: 340, count: 9 },
    icon: 0,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["покачивание", "наклон"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["замах", "двойной разрыв", "возврат"] },
    ],
  },
  {
    id: "shield",
    num: "02",
    name: "Щитоносец",
    latin: "SHIELDBEARER",
    role: "бастион",
    threat: 2,
    hp: 6,
    spd: 2,
    dmg: 3,
    accent: "#7f8ba0",
    desc: "Ходячий бастион. Широкий корпус наполовину укрыт потёртым баклером, шлем с прорезью. Фронт не пробить — заходи с флангов.",
    traits: ["лист 72×72", "баклер до половины тела", "шлем с прорезью"],
    row: { src: "sprites/sheet-01.png", w: 2103, h: 748, y: 392, rh: 340, count: 9 },
    icon: 1,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["щит качается", "блик прорези"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["отвод", "баш щитом", "возврат"] },
    ],
  },
  {
    id: "spitter",
    num: "03",
    name: "Плевун",
    latin: "SPITTER",
    role: "стрелок",
    threat: 2,
    hp: 3,
    spd: 3,
    dmg: 3,
    accent: "#b06a4a",
    desc: "Стрелок роя. Раскрытая глотка-жерло во всё комкообразное тело. Держит дистанцию и плюётся кислотой через щели в строю.",
    traits: ["лист 64×64", "глотка-жерло", "поза плевка"],
    row: { src: "sprites/sheet-02.png", w: 2172, h: 724, y: 25, rh: 335, count: 9 },
    icon: 2,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["глотка пульсирует", "сглот"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["набор в щёки", "плевок", "стекание"] },
    ],
  },
  {
    id: "toxic",
    num: "04",
    name: "Токсик",
    latin: "TOXIC",
    role: "заражение",
    threat: 3,
    hp: 4,
    spd: 2,
    dmg: 4,
    accent: "#8fa04a",
    desc: "Раздутый живот с пузырями слизи под кожей, утолщённые ноги. При атаке пузырь надувается и лопается облаком заразы.",
    traits: ["лист 68×68", "пузыри слизи", "лопающийся нарыв"],
    row: { src: "sprites/sheet-02.png", w: 2172, h: 724, y: 382, rh: 335, count: 9 },
    icon: 3,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["пузыри перетекают", "вздутие"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["надув пузыря", "раздувание", "разрыв"] },
    ],
  },
  {
    id: "tank",
    num: "05",
    name: "Таран",
    latin: "RAM",
    role: "танк",
    threat: 4,
    hp: 8,
    spd: 2,
    dmg: 5,
    accent: "#c0453a",
    desc: "Гора мышц. Кулаки с шипами волочатся по земле, ноги короткие, поступь медленная и тяжёлая. Каждый шаг слышен за две комнаты.",
    traits: ["лист 80×80", "кулаки с шипами", "тяжёлая поступь"],
    row: { src: "sprites/sheet-03.png", w: 2172, h: 724, y: 20, rh: 335, count: 9 },
    icon: 4,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["сжимает кулаки", "разминка"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["замах наверх", "сокрушение", "возврат"] },
    ],
  },
  {
    id: "buffer",
    num: "06",
    name: "Ковёр",
    latin: "WEAVER",
    role: "ткач",
    threat: 3,
    hp: 5,
    spd: 3,
    dmg: 2,
    accent: "#a07848",
    desc: "Ткацкий монстр. Жвалы-клешни, лохмотья ткани на панцире. Выбрасывает лапти-пряди, баффая союзников рядом с собой.",
    traits: ["лист 68×68", "жвалы-клешни", "баффает союзников"],
    row: { src: "sprites/sheet-03.png", w: 2172, h: 724, y: 382, rh: 335, count: 9 },
    icon: 5,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["щелчок жвал", "перебор нитей"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["подъём", "бросок прядей", "осаживание"] },
    ],
  },
  {
    id: "bomber",
    num: "07",
    name: "Бомбер",
    latin: "BOMBER",
    role: "подрыв",
    threat: 3,
    hp: 2,
    spd: 4,
    dmg: 6,
    accent: "#d07a3a",
    desc: "Сферическое тело, короткие лапки, фитиль-антенна на макушке. Бежит в упор и занимает позу самоподрыва. Убей до вспышки.",
    traits: ["лист 60×60", "фитиль-антенна", "самоподрыв"],
    row: { src: "sprites/sheet-04.png", w: 2079, h: 756, y: 22, rh: 350, count: 9 },
    icon: 6,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["фитиль тлеет", "покачивание"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["раздутие", "растрескивание", "вспышка"] },
    ],
  },
  {
    id: "sprinter",
    num: "08",
    name: "Спринтер",
    latin: "SPRINTER",
    role: "хищник",
    threat: 3,
    hp: 3,
    spd: 6,
    dmg: 4,
    accent: "#b03a4a",
    desc: "Хищник-таран. Наклонённый вперёд корпус, длинные задние ноги, когти. Рывок с прогибом сбивает с ног и рвёт строй.",
    traits: ["лист 64×64", "4 разных кадра бега", "рывок с прогибом"],
    row: { src: "sprites/sheet-04.png", w: 2079, h: 756, y: 398, rh: 345, count: 9 },
    icon: 7,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["дрожь засады", "присяд"] },
      { key: "walk", label: "Бег", short: "БЕГ", frames: [2, 3, 4, 5], subs: ["выброс", "полёт", "сбор с прогибом", "постановка когтя"] },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["прогиб", "рывок", "приземление"] },
    ],
  },
  {
    id: "burrower",
    num: "09",
    name: "Рыхлитель",
    latin: "BURROWER",
    role: "подземный",
    threat: 4,
    hp: 5,
    spd: 4,
    dmg: 5,
    accent: "#8a7a5a",
    desc: "Подземный охотник. Когтистые лопаты-конечности, панцирь сегментами, пригнутая стойка. Выпрыгивает из-под земли под ногами.",
    traits: ["лист 72×72", "2 кадра выхода + 2 прыжка", "лопаты-когти"],
    row: { src: "sprites/sheet-05.png", w: 2172, h: 724, y: 15, rh: 345, count: 9 },
    icon: 8,
    states: [
      { key: "emerge", label: "Выход из земли", short: "ВЫХОД", frames: [0, 1], subs: ["разлом", "полувыход"], telegraph: true },
      { key: "leap", label: "Прыжок", short: "ПРЫЖОК", frames: [2, 3], subs: ["дуга", "приземление"] },
      { key: "idle", label: "Стойка", short: "СТОЙКА", frames: [4, 5], subs: ["скрежет когтей", "пригиб"] },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["подъём лопаты", "рассечение", "возврат"] },
    ],
  },
  {
    id: "collector",
    num: "10",
    name: "Сборщик",
    latin: "COLLECTOR",
    role: "вор",
    threat: 2,
    hp: 4,
    spd: 4,
    dmg: 2,
    accent: "#c9963c",
    desc: "Многорукий вор. Пять тонких рук, мешок с награбленным за спиной, жадно оглядывается. Несёт добычу — не дай уйти живым.",
    traits: ["лист 68×68", "5 рук", "мешок с награбленным"],
    row: { src: "sprites/sheet-05.png", w: 2172, h: 724, y: 385, rh: 330, count: 9 },
    icon: 9,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["шарьяние в мешке", "оглядка"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["хват", "заталкивание", "ликование"] },
    ],
  },
  {
    id: "wasp",
    num: "11",
    name: "Оса",
    latin: "WASP",
    role: "летун",
    threat: 2,
    hp: 2,
    spd: 6,
    dmg: 3,
    accent: "#c9a03c",
    desc: "Летающая игла. Острые крылья в двух фазах взмаха, жало на весу, тело вытянуто в полёте. Тень под ней меньше самой осы.",
    traits: ["лист 64×64", "две фазы взмаха", "тень меньше тела"],
    row: { src: "sprites/sheet-06.png", w: 2172, h: 724, y: 25, rh: 330, count: 9 },
    icon: 10,
    states: [
      { key: "idle", label: "Зависание", short: "ЗАВИСАНИЕ", frames: [0, 1], subs: ["взмах вверх", "взмах вниз"] },
      { key: "walk", label: "Полёт", short: "ПОЛЁТ", frames: [2, 3, 4, 5], subs: ["фаза 1", "фаза 2", "фаза 3", "фаза 4"] },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["наклон", "пике жалом", "подъём"] },
    ],
  },
  {
    id: "resonator",
    num: "12",
    name: "Резонатор",
    latin: "RESONATOR",
    role: "диффузор",
    threat: 3,
    hp: 4,
    spd: 2,
    dmg: 4,
    accent: "#9a6a8a",
    desc: "Живой кристалл-диффузор. Гранёный корпус с рупором-устьем. При атаке пульсирует кольцами звука, оглушая строй.",
    traits: ["лист 64×64", "гранёный корпус", "кольца звука"],
    row: { src: "sprites/sheet-06.png", w: 2172, h: 724, y: 380, rh: 335, count: 9 },
    icon: 11,
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["перелив граней", "гул"] },
      { key: "walk", label: "Ходьба", short: "ХОДЬБА", frames: [2, 3, 4, 5], subs: WALK_SUBS },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["раскрытие устья", "кольца звука", "затухание"] },
    ],
  },
  {
    id: "serpentine",
    num: "13",
    name: "Змея",
    latin: "SERPENTINE",
    role: "ползун",
    threat: 3,
    hp: 4,
    spd: 5,
    dmg: 4,
    accent: "#a08a4a",
    desc: "Безногая S-волна. Змеиная голова с раскрытым капюшоном-гривой. Ползучий цикл из четырёх разных фаз волны.",
    traits: ["лист 68×68", "S-волна тела", "капюшон-грива"],
    row: { src: "sprites/sheet-07.png", w: 1983, h: 793, y: 15, rh: 350, count: 9 },
    icon: 12,
    states: [
      { key: "walk", label: "Ползучий цикл", short: "ВОЛНА", frames: [0, 1, 2, 3], subs: ["гребень у головы", "волна в середине", "гребень у хвоста", "сбор"] },
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [4, 5], subs: ["грива раскрыта", "язык"] },
      { key: "attack", label: "Атака", short: "АТАКА", frames: [6, 7, 8], subs: ["кольцо назад", "бросок-укус", "откат"] },
    ],
  },
];

export const BOSSES: EnemyDef[] = [
  {
    id: "bonebreaker",
    num: "Б1",
    name: "Костолом",
    latin: "BONEBREAKER",
    role: "остов",
    threat: 5,
    hp: 10,
    spd: 2,
    dmg: 8,
    accent: "#cfc3a0",
    desc: "Ходячий остов из костей и шипов. Плечи-жернова перемалывают всё, что попадает между плитами. Костяная пыль стоит столбом.",
    traits: ["лист 128×128", "плечи-жернова", "костяная пыль"],
    row: { src: "sprites/sheet-08.png", w: 1983, h: 793, y: 15, rh: 360, count: 8 },
    icon: 13,
    boss: true,
    attacks: [
      { name: "Двойной молот", desc: "наверхие обоих костяных дубин и обрушение в землю" },
      { name: "Костяной веер", desc: "широкий горизонтальный взмах на 180°" },
    ],
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["челюсть скрипит", "покачивание"] },
      { key: "telegraph", label: "Телеграф · жернова", short: "ТЕЛЕГРАФ", frames: [2, 3], subs: ["жернова вверх", "пыль и напряжение"], telegraph: true },
      { key: "attackA", label: "Атака А · Двойной молот", short: "АТАКА А", frames: [4, 5], subs: ["замах", "обрушение"] },
      { key: "attackB", label: "Атака Б · Костяной веер", short: "АТАКА Б", frames: [6, 7], subs: ["разворот", "веер"] },
    ],
  },
  {
    id: "broodmother",
    num: "Б2",
    name: "Плевунья-матка",
    latin: "BROODMOTHER",
    role: "улей",
    threat: 5,
    hp: 10,
    spd: 1,
    dmg: 7,
    accent: "#a89a4a",
    desc: "Распухшая глотка-улей. Из жерла выбираются малые плевуны и занимают позиции. Пока матка жива — рой не кончается.",
    traits: ["лист 128×128", "глотка-улей", "спавнит малых"],
    row: { src: "sprites/sheet-08.png", w: 1983, h: 793, y: 395, rh: 385, count: 8 },
    icon: 14,
    boss: true,
    attacks: [
      { name: "Извержение", desc: "выкашливает партию малых плевунов на поле" },
      { name: "Миномётный залп", desc: "веер желчных мин по дуге через всё поле" },
    ],
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["мешки пульсируют", "дыхание жерла"] },
      { key: "telegraph", label: "Телеграф · надув глотки", short: "ТЕЛЕГРАФ", frames: [2, 3], subs: ["глотка надувается", "корпус волной"], telegraph: true },
      { key: "attackA", label: "Атака А · Извержение", short: "АТАКА А", frames: [4, 5], subs: ["спазм", "малые вылезают"] },
      { key: "attackB", label: "Атака Б · Залп", short: "АТАКА Б", frames: [6, 7], subs: ["выплёв", "мины в полёте"] },
    ],
  },
  {
    id: "demolisher",
    num: "Б3",
    name: "Подрывник",
    latin: "DEMOLISHER",
    role: "нарыв",
    threat: 5,
    hp: 9,
    spd: 3,
    dmg: 9,
    accent: "#d07a3a",
    desc: "Бомбер-исполин. Бочки-нарывы по всему телу, фитиль в огне. Каждый нарыв — отдельный заряд, и он знает об этом.",
    traits: ["лист 128×128", "бочки-нарывы", "фитиль в огне"],
    row: { src: "sprites/sheet-09.png", w: 1983, h: 793, y: 15, rh: 360, count: 8 },
    icon: 15,
    boss: true,
    attacks: [
      { name: "Цепная детонация", desc: "прыжок-обрушение с серией взрывов вокруг" },
      { name: "Разброс бочек", desc: "швыряет зажжённые бочки по секторам" },
    ],
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["нарывы пульсируют", "фитиль искрит"] },
      { key: "telegraph", label: "Телеграф · раздутие", short: "ТЕЛЕГРАФ", frames: [2, 3], subs: ["корпус раздувается", "фитиль вспыхивает"], telegraph: true },
      { key: "attackA", label: "Атака А · Детонация", short: "АТАКА А", frames: [4, 5], subs: ["прыжок", "цепной разрыв"] },
      { key: "attackB", label: "Атака Б · Бочки", short: "АТАКА Б", frames: [6, 7], subs: ["замах", "бросок"] },
    ],
  },
  {
    id: "colossus",
    num: "Б4",
    name: "Колосс",
    latin: "COLOSSUS",
    role: "монолит",
    threat: 5,
    hp: 10,
    spd: 2,
    dmg: 9,
    accent: "#8f8a7c",
    desc: "Танк-исполин. Стволы рук-пестов, каменная броня на ремнях. Шаг Колосса отмечает землю трещинами на десятки метров.",
    traits: ["лист 128×128", "руки-песты", "каменная броня"],
    row: { src: "sprites/sheet-09.png", w: 1983, h: 793, y: 395, rh: 385, count: 8 },
    icon: 16,
    boss: true,
    attacks: [
      { name: "Пест-дробилка", desc: "вертикальное дробление сектора обоими пестами" },
      { name: "Шаг катастрофы", desc: "стомп с кольцевой ударной волной осколков" },
    ],
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["тремор земли", "осыпь"] },
      { key: "telegraph", label: "Телеграф · подъём пестов", short: "ТЕЛЕГРАФ", frames: [2, 3], subs: ["песты вверх", "каменная пыль"], telegraph: true },
      { key: "attackA", label: "Атака А · Дробилка", short: "АТАКА А", frames: [4, 5], subs: ["пик замаха", "дробление"] },
      { key: "attackB", label: "Атака Б · Катастрофа", short: "АТАКА Б", frames: [6, 7], subs: ["стомп", "кольцо осколков"] },
    ],
  },
  {
    id: "reaper",
    num: "Б5",
    name: "Жнец",
    latin: "REAPER",
    role: "тень",
    threat: 5,
    hp: 8,
    spd: 5,
    dmg: 8,
    accent: "#8a4a52",
    desc: "Уникальная роль — убийца. Капюшон без лица, косы-когти, плывёт над землёй, не оставляя тени. Чистый силуэт — чистая смерть.",
    traits: ["лист 128×128", "косы-когти", "парит над землёй"],
    row: { src: "sprites/sheet-07.png", w: 1983, h: 793, y: 380, rh: 400, count: 7 },
    icon: 17,
    boss: true,
    attacks: [
      { name: "Перекрёстное рассечение", desc: "Х-образный сдвоенный удар косами" },
      { name: "Веер теней", desc: "бросок веера теневых клинков по дуге" },
    ],
    states: [
      { key: "idle", label: "Покой", short: "ПОКОЙ", frames: [0, 1], subs: ["дрейф", "плащ волной"] },
      { key: "telegraph", label: "Телеграф · подъём кос", short: "ТЕЛЕГРАФ", frames: [2, 3], subs: ["одна коса", "обе косы вверх"], telegraph: true },
      { key: "attackA", label: "Атака А · Рассечение", short: "АТАКА А", frames: [4, 5], subs: ["скрест", "разрез"] },
      { key: "attackB", label: "Атака Б · Веер теней", short: "АТАКА Б", frames: [6], subs: ["веер клинков"] },
    ],
  },
];

export const ALL: EnemyDef[] = [...ENEMIES, ...BOSSES];

export const ICONS_SHEET = { src: "sprites/icons.png", w: 1536, h: 1024, cols: 6, rows: 3 };

export function frameMeta(e: EnemyDef) {
  const meta: { i: number; state: string; sub: string; telegraph?: boolean }[] = [];
  e.states.forEach((s) =>
    s.frames.forEach((f, k) =>
      meta.push({ i: f, state: s.short, sub: s.subs[k] ?? "", telegraph: s.telegraph })
    )
  );
  return meta.sort((a, b) => a.i - b.i);
}

export const TOTAL_FRAMES = ALL.reduce((n, e) => n + e.row.count, 0);
