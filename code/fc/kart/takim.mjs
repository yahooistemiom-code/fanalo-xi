// one man against a whole team: the two lines above the bars. Read by the card (klasik.mjs) and by the last look (kod/kartsec.mjs), so both know the very same words
export const takimBaslik = s => { const ne = /\b(goals|assists|points|wins|trophies|titles)\b/i.exec(`${s.alt ?? ''} ${s.ust ?? ''}`)?.[1]; return ne ? [`More ${ne.toLowerCase()} than`, `all of ${s.lose.ad}`] : s.satirlar?.length === 2 ? s.satirlar : ['More than', `all of ${s.lose.ad}`]; };
export const ulkeMi = s => String(s.lose?.crest ?? '').includes('milli-');
