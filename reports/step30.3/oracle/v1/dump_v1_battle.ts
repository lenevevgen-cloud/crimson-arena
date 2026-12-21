// Оракул v1 (battle 64×64): эталонный RGBA и силуэт каждого класса через renderCharacter + toRGBA.
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/port1/oracle/dump_v1_battle.ts > /tmp/tsx_oracle/v1_battle_oracle.json
import { renderCharacter, CLASS_IDS } from '../../reference/characters.ts';
const out: any = { classes: {} };
for (const id of CLASS_IDS) {
  out.classes[id] = {};
  for (const premium of [false, true]) {
    const g = renderCharacter(id, { premium, portrait: false });
    const rgba = g.toRGBA();
    const sil = g.toRGBA({ silhouette: true });
    out.classes[id][premium ? 'premium' : 'base'] = { rgba: Array.from(rgba), silhouette: Array.from(sil), size: g.W };
  }
}
console.log(JSON.stringify(out));
