import json, statistics as st, glob
FILES = {  # (сложность, дерево): [файлы по сидам]
 (0,'empty'):['res_d0_empty.json','res_d0_empty_s2000.json','res_d0_empty_s3000.json'],
 (1,'empty'):['res_d1_empty.json','res_d1_empty_s2000.json','res_d1_empty_s3000.json'],
 (2,'empty'):['res_d2_empty.json','res_d2_empty_s2000.json','res_d2_empty_s3000.json'],
}
def sum_rounds(path, upto=7):
    r = json.load(open(path))
    return sum(x['coins'] for x in r if x['level'] <= upto)
print('Σ монет раундов 1–7 по сидам (база 1000 / 2000 / 3000):')
for k, fs in FILES.items():
    v = [sum_rounds(f) for f in fs]
    print(f'  сложность {k[0]} ({["Рядовой","Ветеран","Кошмар"][k[0]]}), дерево {k[1]}: {v}  среднее {st.mean(v):.0f}  разброс {min(v)}–{max(v)}')
print('Элиты/монстры на 1–7 (база 1000):')
for f in FILES[(0,'empty')][:1]+FILES[(1,'empty')][:1]+FILES[(2,'empty')][:1]:
    r = json.load(open(f)); print(' ', f, [x['monsters'] for x in r if x['level']<=7], 'cleared', all(x.get('cleared') for x in r))
