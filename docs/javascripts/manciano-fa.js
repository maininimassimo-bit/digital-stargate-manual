(()=>{
const data=[["1",101,"24h",20,-104,-13,1],["1",102,"24h",40,-108,-14,-2],["2",103,"24h",60,-112,-15,-5],["1",101,"08-20",10,-104,-13,2],["1",102,"08-20",20,-108,-14,-1],["2",103,"08-20",30,-112,-15,-4],["1",101,"20-08",10,-104,-13,0],["1",102,"20-08",20,-108,-14,-3],["2",103,"20-08",30,-112,-15,-6]];
const el=id=>document.getElementById(id);
function render(){const j=+el('sort').value,sim=el('sim').value,r=data.filter(x=>x[2]===el('period').value&&(!sim||sim===x[0])).sort((a,b)=>b[j]-a[j]),m=Math.max(1,...r.map(x=>x[3]));el('count').textContent=r.length+' eNodeB · '+r.reduce((n,x)=>n+x[3],0)+' campioni';document.querySelector('tbody').innerHTML=r.map(x=>'<tr><td>'+x[1]+'</td><td>'+x[0]+'</td><td><i style="width:'+100*x[3]/m+'px"></i>'+x[3]+'</td>'+x.slice(4).map(n=>'<td>'+n.toLocaleString('it-IT')+'</td>').join('')+'</tr>').join('')}
document.querySelectorAll('select').forEach(e=>e.onchange=render);render()
})();
