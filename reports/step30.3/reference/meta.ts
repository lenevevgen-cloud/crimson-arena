import type { ClassId } from './characters';

export interface DetailItem {
  name: string; // English technical detail name (used in prompts & docs)
  ru: string; // Short Russian label for UI
  x: number; // design-space marker X (0..64 grid before centering shift)
  y: number; // design-space marker Y (0..64 grid)
}

export interface ClassMeta {
  id: ClassId;
  code: string;
  name: string; // Russian callsign
  enName: string;
  roleRu: string;
  roleEn: string;
  contourRu: string; // contour summary in Russian
  weaponRu: string;
  weaponEn: string;
  descriptionEn: string; // fills {ОПИСАНИЕ КЛАССА} in prompts
  paletteNoteEn: string;
  stats: { hp: number; speed: number; armor: number };
  details: DetailItem[]; // 14 named detail elements per sprite
  premiumExtras: { name: string; ru: string }[]; // named additions in premium skin
}

export const CLASSES: ClassMeta[] = [
  {
    id: 'vanguard',
    code: 'VG-01',
    name: 'Авангард',
    enName: 'Vanguard',
    roleRu: 'Штурмовой десантник',
    roleEn: 'Breacher',
    contourRu: 'Квадратный шлем с противогазом, широкий прямоугольный наплечник, компактный дробовик, устойчивая стойка',
    weaponRu: 'Буллпап-дробовик «СВ-12»',
    weaponEn: 'SV-12 bullpup combat shotgun',
    descriptionEn:
      'Heavily armored frontline breacher (codename Vanguard), full body right-facing side view. Head: boxy angular steel-blue tactical helmet with flat picatinny crown mount, a bold vertical warm-orange stripe on the left cheek shell, a rectangular comm earpiece on the side, a narrow horizontal cyan visor slit, and a protruding blocky gas-mask respirator snout on the right with a round warm-orange filter drum containing a dark grille. Torso: broad square steel-blue chest plate with an orange chest chevron and triple vertical cooling vents, warm orange padded neck gaiter, dark utility belt with buckle and two small orange hip pouches. Shoulder: one very wide flat-topped square shoulder pauldron with a diagonal orange stripe and two rivets. Back: rectangular rear power pack with a canister, strap seams and a small orange pressure cell. Legs: thick armored legs in a wide planted squared stance, knee guards, orange shin bands, chunky square-toed heavy boots with lighter toe caps facing right. Weapon: chunky bullpup shotgun held horizontally at chest height pointing right, with top rail, orange side heat shield, box magazine, pistol grip and a slotted barrel shroud ending in a wide rectangular muzzle brake. Stance: low, wide, heavy, squared shoulders, compact center of mass.',
    paletteNoteEn:
      'Steel-blue armor #4a5b8c and #6b7fb0, warm orange accents #e2653f and #f2a25c, cool cyan rim light and visor #9fd8f0, dark outlines #1c1f2e.',
    stats: { hp: 165, speed: 72, armor: 88 },
    details: [
      { name: 'Round orange gas-mask filter drum with dark grille', ru: 'Фильтр противогаза с решёткой', x: 40, y: 20 },
      { name: 'Narrow cyan visor slit under helmet brow', ru: 'Узкая циановая щель визора', x: 35, y: 13 },
      { name: 'Vertical warm-orange racing stripe on helmet', ru: 'Оранжевая полоса на шлеме', x: 28, y: 14 },
      { name: 'Rectangular side comm earpiece module', ru: 'Боковой блок связи на шлеме', x: 22, y: 16 },
      { name: 'Flat picatinny crown rail on helmet top', ru: 'Верхняя планка на куполе шлема', x: 30, y: 6 },
      { name: 'Oversized square shoulder pauldron with diagonal orange stripe', ru: 'Широкий наплечник с косой полосой', x: 34, y: 26 },
      { name: 'Chest plate orange chevron and triple cooling vents', ru: 'Шеврон на груди и три вентиляции', x: 27, y: 35 },
      { name: 'Warm-orange padded neck gaiter folds', ru: 'Оранжевый подшлемный воротник', x: 28, y: 22 },
      { name: 'Dark utility belt with rectangular buckle', ru: 'Пояс с пряжкой', x: 32, y: 40 },
      { name: 'Two small orange hip ammo pouches with seam lines', ru: 'Два оранжевых подсумка на поясе', x: 25, y: 40 },
      { name: 'Rear power backpack with straps and orange pressure cell', ru: 'Ранец с ремнями и оранжевой ячейкой', x: 18, y: 27 },
      { name: 'Front greave with horizontal orange shin band', ru: 'Наколенник и оранжевый обод голени', x: 36, y: 54 },
      { name: 'Heavy square-toed assault boot with lighter toe cap', ru: 'Тяжёлый ботинок со светлым носком', x: 40, y: 60 },
      { name: 'Bullpup shotgun SV-12 with orange heat shield and slotted barrel shroud', ru: 'Дробовик СВ-12 с кожухом и теплозащитой', x: 53, y: 30 },
    ],
    premiumExtras: [
      { name: 'Gold (#d4a437) crown rail trim, brow trim and small gold diamond crest', ru: 'Золотая планка, бровь и ромбовидный герб' },
      { name: 'Gold pauldron edge trim plus a glowing cyan (#9fd8f0) shoulder-pad node', ru: 'Золотая окантовка наплечника и светящийся узел' },
      { name: 'Gold chest plate border trims and gold belt buckle', ru: 'Золотые кромки нагрудника и золотая пряжка' },
      { name: 'Gold greave stripe and gold boot cuff trims', ru: 'Золотые полосы на голенях и манжетах сапог' },
      { name: 'Gold shotgun top-rail inlay, gold muzzle band and gold magazine baseplate', ru: 'Золотые планка ствола, дульный обод и крышка магазина' },
      { name: 'Brighter full-cyan visor fill and glowing cyan weapon energy strip', ru: 'Усиленное свечение визора и энергополосы оружия' },
    ],
  },
  {
    id: 'recon',
    code: 'RC-02',
    name: 'Следопыт',
    enName: 'Recon',
    roleRu: 'Разведчик-марксман',
    roleEn: 'Marksman Scout',
    contourRu: 'Острый капюшон с «клювом» визора, длинная антенна назад-вверх, две оранжевые ленты шарфа, очень длинная винтовка и широкий выпад',
    weaponRu: 'Рельсотрон «ЛР-4»',
    weaponEn: 'LR-4 long rail rifle',
    descriptionEn:
      'Lean long-range recon marksman (codename Recon), full body right-facing side view. Head: pointed soft tactical hood in dark steel-blue cloth with visible fold creases, wrapping an angular metal beak-like faceplate that juts forward right, an angled glowing cyan visor slit, and a warm-orange cheek stripe. Antenna: a tall thin whip antenna angled up-left from the back of the hood reaching near the top of the frame with a tiny bright orange beacon square at its tip. Scarf: two long jagged warm-orange scarf tails streaming horizontally to the left from the neck, clearly separated by a gap, plus a high dark cowl collar. Torso: slim forward-leaning chest with a small angular steel-blue chest plate carrying an orange chevron, dark harness strap seam, narrow belt with buckle and a small rectangular comm pack on the back. Legs: deep wide marksman lunge stance on the ground — rear leg extended diagonally back-left, front leg bent forward right, both feet planted firmly on the bottom edge, slim greaves with orange straps and pointed lunge boots with lighter toe caps. Weapon: extra-long slender sci-fi rail rifle held pointing right — long stock, rectangular receiver with an orange energy rail stripe, big sniper scope on top with a cyan objective lens and small adjustment turret, long barrel shroud with three glowing cyan induction coils and a folded bipod bar tucked beneath, twin forked muzzle prongs leaving an open slot at the very front tip, and an angled box magazine below. Silhouette keywords: beak hood, tall back antenna, two orange scarf ribbons, very long forked railgun, wide sprinter lunge.',
    paletteNoteEn:
      'Steel-blue armor #4a5b8c and #6b7fb0, warm orange scarf and accents #e2653f and #f2a25c, cool cyan coils, visor and lens #9fd8f0, dark outlines #1c1f2e.',
    stats: { hp: 95, speed: 98, armor: 42 },
    details: [
      { name: 'Pointed recon hood with fold creases and rim light', ru: 'Острый капюшон со складками', x: 27, y: 10 },
      { name: 'Angular beak faceplate with orange cheek stripe', ru: 'Клиновидная пластина с оранжевой полосой', x: 36, y: 18 },
      { name: 'Angled cyan visor slit', ru: 'Косой циановый визор', x: 36, y: 13 },
      { name: 'Amber beacon on tall back-slanted whip antenna', ru: 'Маячок на длинной антенне', x: 15, y: 2 },
      { name: 'Twin forked warm-orange scarf tails streaming left', ru: 'Две оранжевые ленты шарфа', x: 12, y: 22 },
      { name: 'Compact comm backpack with small antenna box', ru: 'Маленький радиоранец за спиной', x: 21, y: 31 },
      { name: 'Sloped chest plate with small orange chevron', ru: 'Накидной панцирь с шевроном', x: 31, y: 28 },
      { name: 'Narrow belt with rectangular buckle', ru: 'Узкий пояс с пряжкой', x: 30, y: 37 },
      { name: 'Large sniper scope with cyan objective lens and turret', ru: 'Прицел с циановой линзой и барабаном', x: 40, y: 23 },
      { name: 'Long rail receiver with orange energy stripe', ru: 'Ствольная коробка с оранжевым рельсом', x: 40, y: 29 },
      { name: 'Three cyan induction coils on barrel shroud', ru: 'Три циановые катушки на стволе', x: 54, y: 27 },
      { name: 'Twin forked railgun muzzle prongs with open slot', ru: 'Двурогая вилка дула', x: 60, y: 24 },
      { name: 'Lunge shin greave with orange strap wrap', ru: 'Поножа с оранжевой обмоткой', x: 39, y: 54 },
      { name: 'Pointed lunge boot with lighter toe cap', ru: 'Вытянутый сапог с пяткой на земле', x: 42, y: 60 },
    ],
    premiumExtras: [
      { name: 'Gold (#d4a437) hood crown trim lines following the hood peak', ru: 'Золотые кромки по контуру капюшона' },
      { name: 'Gold beak faceplate brow line and gold chest plate borders', ru: 'Золотой кант «клюва» и золотые грани панциря' },
      { name: 'Gold thread trim along both orange scarf tails', ru: 'Золотая кайма на обеих лентах шарфа' },
      { name: 'Gold belt buckle, gold boot cuff trim and gold comm-pack band', ru: 'Золотая пряжка, каймы сапог и планка ранца' },
      { name: 'Gold railgun rail line, gold magazine band and glowing cyan weapon core strip', ru: 'Золотая шина рельсотрона и светящаяся вставка' },
      { name: 'Wider high-intensity cyan visor and brighter cyan muzzle fork tip glint', ru: 'Более широкий светящийся визор и блик на дуле' },
    ],
  },
  {
    id: 'cerberus',
    code: 'CB-03',
    name: 'Цербер',
    enName: 'Cerberus',
    roleRu: 'Тяжёлый пулемётчик',
    roleEn: 'Heavy Gunner',
    contourRu: 'Круглый низкий купол без шеи, две вертикальные трубы дымоходов на спине, огромные круглые плечи, массивные столбообразные ноги и роторный пулемёт с барабаном',
    weaponRu: 'Роторный пулемёт «Коса-6»',
    weaponEn: 'Six-barrel rotary minigun',
    descriptionEn:
      'Massive hunched heavy gunner (codename Cerberus), full body right-facing side view. Head: low, wide, perfectly round furnace-dome helmet sitting directly on hunched shoulders with almost no neck, an orange crest band over the dome top, a short glowing cyan eye-slit visor on the right, and a protruding square furnace mouth grille with bright hot orange inner fire and dark vertical bars. Back silhouette: two tall vertical industrial exhaust stacks/chimneys with flared caps and orange heat bands rising straight up behind the left shoulder — the taller one reaching near the top of the frame — plus a rounded cylindrical boiler backpack on the far left with a wide orange pressure tank band. Shoulders and torso: huge rounded dome-like pauldrons on round shoulders with orange hazard stripe, wide hunched boiler chest armor with dark cooling vents and a small orange badge, a diagonal warm-orange bandolier strap across the chest segmented into cartridge pockets with bright brass-orange tips, and a heavy dark belt with buckle. Legs: very thick column-like legs planted wide apart, oversized rectangular greaves with thick orange shin bands and enormous heavy blocky boots touching the bottom edge. Weapon: massive rotary minigun held at hip level pointing right — bulky boxy receiver housing with an orange cooling jacket, a large round under-barrel ammo drum with an orange circular lid and dark central hub hanging below the gun, three crisp parallel barrel strips separated by dark grooves and a wider vertical muzzle clamp collar at the front. Stance: immovable hulking silhouette, wide column legs, head tucked into shoulders.',
    paletteNoteEn:
      'Steel-blue armor #4a5b8c and #6b7fb0, warm orange furnace glow, bandolier and straps #e2653f and #f2a25c, cool cyan rim light and optic #9fd8f0, outlines #1c1f2e.',
    stats: { hp: 240, speed: 46, armor: 95 },
    details: [
      { name: 'Twin vertical exhaust stacks with flared caps and orange heat bands', ru: 'Две вертикальные трубы с оранжевыми полосами', x: 18, y: 3 },
      { name: 'Boiler backpack with wide orange pressure tank band', ru: 'Бойлерный ранец с оранжевым поясом', x: 13, y: 30 },
      { name: 'Round low furnace-dome helmet with orange crest band', ru: 'Круглый купол шлема с оранжевым гребнем', x: 28, y: 13 },
      { name: 'Short cyan optic eye-slit visor', ru: 'Короткая циановая глазная щель', x: 35, y: 14 },
      { name: 'Glowing furnace mouth grille with orange fire and vertical bars', ru: 'Светящаяся жаровня с решёткой', x: 36, y: 21 },
      { name: 'Huge rounded pauldron with diagonal orange hazard stripe', ru: 'Круглый наплечник с оранжевой полосой', x: 38, y: 30 },
      { name: 'Segmented warm-orange bandolier across chest with brass tips', ru: 'Патронташ через грудь с латунными гильзами', x: 23, y: 28 },
      { name: 'Boiler chest cooling vents and small orange badge', ru: 'Вентиляция котла и оранжевый значок', x: 35, y: 28 },
      { name: 'Heavy utility belt with square buckle', ru: 'Тяжёлый пояс с квадратной пряжкой', x: 26, y: 41 },
      { name: 'Massive rectangular greaves with thick orange shin plate', ru: 'Широкие поножи с оранжевой накладкой', x: 34, y: 50 },
      { name: 'Oversized blocky boots with light toe caps', ru: 'Огромные блочные сапоги', x: 40, y: 60 },
      { name: 'Round under-gun ammo drum with orange lid and dark hub', ru: 'Круглый барабан боекомплекта', x: 41, y: 42 },
      { name: 'Minigun receiver with orange cooling jacket', ru: 'Приёмник пулемёта с оранжевой обечайкой', x: 44, y: 35 },
      { name: 'Triple parallel rotary barrel cluster with muzzle clamp collar', ru: 'Блок трёх стволов с дульным хомутом', x: 55, y: 33 },
    ],
    premiumExtras: [
      { name: 'Gold (#d4a437) stack bands, boiler-pack top trim and dome crown trim', ru: 'Золотые кольца на трубах, ранце и куполе' },
      { name: 'Gold furnace-mouth rim line above the glowing grille', ru: 'Золотая окантовка жаровни над решёткой' },
      { name: 'Gold pauldron curve trim and glowing cyan shoulder-pad node', ru: 'Золотой дуговой кант наплечника и светящийся узел' },
      { name: 'Gold bandolier stitch line, gold chest border trims and gold belt buckle', ru: 'Золотая нить на патронташе, кромки груди и пряжка' },
      { name: 'Gold greave edge lines, gold drum lid marks and gold receiver band', ru: 'Золотые кромки поножей, барабана и приёмника' },
      { name: 'Glowing cyan weapon energy core on receiver, gold barrel clamp accent and wider cyan optic slit', ru: 'Светящееся ядро на пулемёте и расширенный визор' },
    ],
  },
  {
    id: 'specter',
    code: 'SP-04',
    name: 'Спектр',
    enName: 'Specter',
    roleRu: 'Фазовый диверсант',
    roleEn: 'Phase Striker',
    contourRu: 'Хищный обратный гребень шлема, два острых загнутых крыла-стабилизатора назад-вверх, узкий торс в наклоне и длинный изогнутый моноклинок вверх-вправо',
    weaponRu: 'Моноклинок «Хвост кометы»',
    weaponEn: 'Curved mono-molecular katana',
    descriptionEn:
      'Sleek agile phase-striker duelist (codename Specter), full body right-facing side view. Head: sharp raptor-like aerodynamic steel helmet with a very long swept-back blade crest extending back-left to a fine point near the top-left, a pointed raptor nose facing right, cheek seam lines, and an aggressive slanted cyan visor slash. Back silhouette: two rigid swept triangular dorsal thruster fins angled up-left like folded wings (an upper larger fin with an orange or gold spine and a lower flatter blade fin), a small dark rectangular power pack, and a short tattered dark-blue half-cape with a warm-orange inner lining hanging from the back hip with a jagged hem. Torso: narrow forward-leaning athletic body in dark suit, sleek angled steel chest plate crossed by a glowing energy conduit line (warm orange on base skin, cyan on premium), narrow belt with buckle and one compact swept-back shoulder pauldron. Legs: coiled forward-leaning crouch with staggered legs — rear leg bent deeply, front leg stepping forward right with a sharp rear ankle blade fin/spur on the shin, orange shin straps and sleek pointed boots touching the bottom edge. Weapon: one long curved mono-molecular katana held in a two-handed grip across the body, blade sweeping in a graceful arc diagonally up-right from a square guard and wrapped hilt down to a razor point high on the right edge, with a bright edge bevel. Stance: coiled fencer lunge, torso tilted forward, heavy visual diagonal from the swept head crest to the raised katana tip.',
    paletteNoteEn:
      'Steel-blue plates #4a5b8c and #6b7fb0, warm orange lining and accents #e2653f and #f2a25c, cool cyan rim light and visor #9fd8f0, outlines #1c1f2e.',
    stats: { hp: 110, speed: 115, armor: 50 },
    details: [
      { name: 'Long swept-back aerodynamic helmet crest', ru: 'Загнутый назад саблевидный гребень шлема', x: 23, y: 9 },
      { name: 'Raptor cheek plate seam and dark brow line', ru: 'Шов щёчной пластины и кромка брови', x: 34, y: 19 },
      { name: 'Aggressively slanted cyan visor slash', ru: 'Резаная диагональ цианового визора', x: 37, y: 15 },
      { name: 'Upper large swept dorsal fin with orange spine accent', ru: 'Верхний стабилизатор с оранжевым швом', x: 18, y: 20 },
      { name: 'Lower flatter dorsal fin blade with dark crease', ru: 'Нижнее узкое крыло-лезвие', x: 13, y: 27 },
      { name: 'Compact back power unit with orange energy cell', ru: 'Задний блок питания с ячейкой', x: 23, y: 30 },
      { name: 'Tattered half-cape with orange inner lining and ragged hem', ru: 'Рваная полуплащ-накидка с оранжевой подкладкой', x: 17, y: 40 },
      { name: 'Angular chest plate with diagonal orange phase conduit', ru: 'Нагрудная пластина с оранжевым кабелем', x: 31, y: 29 },
      { name: 'Narrow waist belt with square buckle', ru: 'Узкий ремень с пряжкой', x: 27, y: 38 },
      { name: 'Compact sharp shoulder pauldron with orange band', ru: 'Узкий косой наплечник с полосой', x: 31, y: 25 },
      { name: 'Long curved mono-katana blade with bright bevel', ru: 'Изогнутый моноклинок со светлым срезом', x: 48, y: 26 },
      { name: 'Square tsuba guard with orange or gold face and wrapped hilt', ru: 'Квадратная гарда и рукоять', x: 38, y: 33 },
      { name: 'Shin greave with rear ankle blade fin and orange strap', ru: 'Голень с пятковым шипом и ремнём', x: 34, y: 54 },
      { name: 'Sleek pointed lunge boot with light toe bevel', ru: 'Узкий сапог с косым носком', x: 41, y: 60 },
    ],
    premiumExtras: [
      { name: 'Gold (#d4a437) double crest trim lines along the swept helmet crest', ru: 'Двойная золотая окантовка саблевидного гребня' },
      { name: 'Gold dorsal fin spine line and cyan glowing fin tips on both wings', ru: 'Золотой киль крыла и циановые светящиеся кончики стабилизаторов' },
      { name: 'Gold stitch trims along the orange-lined half-cape and gold belt buckle', ru: 'Золотые нашивки на плаще и золотая пряжка' },
      { name: 'Gold pauldron trim with a glowing cyan shoulder node and cyan phase chest conduit', ru: 'Светящийся узел на плече и циановый кабель на груди' },
      { name: 'Solid gold (#d4a437) tsuba guard, gold hilt pommel and gold shin trim line', ru: 'Цельная золотая гарда, навершие и золотой шов на голени' },
      { name: 'Continuous glowing cyan mono-edge segments on the blade and wider cyan visor', ru: 'Сегменты светящегося цианового режущего края и широкий визор' },
    ],
  },
];

export const CLASS_MAP: Record<ClassId, ClassMeta> = CLASSES.reduce(
  (acc, c) => {
    acc[c.id] = c;
    return acc;
  },
  {} as Record<ClassId, ClassMeta>
);
