// Run the embedded viewer logic without a browser.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const elements = {index:{value:0},band:{value:'20 MHz'},scene:{value:'clock50'}}
const document = {getElementById(id){return elements[id] ??= {}}}
const html = fs.readFileSync('SyncSense.html','utf8')
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0],{document})
for(const line of fs.readFileSync('results/summary.csv','utf8').trim().split('\n').slice(1)){
  const [s,b,m,n,ber,p50,p95] = line.split(',')
  elements.scene.value = s
  elements.band.value = b+' MHz'
  elements.index.value = +n-1
  document.oninput()
  assert.ok(elements.metrics.innerHTML.includes('>'+Number(p95).toFixed(3)+'</td>'))
  assert.ok(elements.caption.textContent.includes(Number(ber).toExponential(2)))
}
elements.scene.value='PTP'
elements.band.value='20 MHz'
elements.index.value=199
document.oninput()
assert.match(elements.label.textContent,/159.5 s/)
console.log('36 groups and PTP replay passed')
