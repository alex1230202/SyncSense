// Regenerate from a sibling checkout of PTP-OffsetLab.
const m = require('../PTP-OffsetLab/src/model.js')
const c = {...m.scenarios.holdover, jitter:0.02, initial:0}
console.log('time_s,offset_ns')
for (const r of m.run(c, m.trace(c, 101), 'PI'))
  if (r.t>=60 && r.t<160) console.log(r.t+','+r.truth*1000)
