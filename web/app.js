'use strict';
const $ = id => document.getElementById(id);
const number = (value, digits=0) => new Intl.NumberFormat('en-CA', {maximumFractionDigits:digits}).format(value);
const km = value => value >= 1000 ? `${number(value/1000,2)} km` : `${number(value,0)} m`;
const text = (tag, content, className) => { const node=document.createElement(tag); node.textContent=content; if(className)node.className=className; return node; };
let analysis, mapData, map, selected, parksLayer, pathsLayer, naturalLayer;
const layersById = new Map();
function exportJSON(value, filename) { const blob=new Blob([JSON.stringify(value,null,2)],{type:'application/json'}); const url=URL.createObjectURL(blob); const link=document.createElement('a'); link.href=url; link.download=filename; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000); }
function choose(id, zoom=true) {
  selected=analysis.parks.find(park=>park.source_row_id===id); if(!selected)return;
  parksLayer.eachLayer(layer=>layer.setStyle(style(layer.feature)));
  const layer=layersById.get(id); layer.setStyle({color:'#083b3c',weight:2.2,fillColor:'#00a889',fillOpacity:.72});layer.bringToFront();
  if(zoom)map.fitBounds(layer.getBounds(),{paddingTopLeft:[30,25],paddingBottomRight:[matchMedia('(max-width:750px)').matches?30:325,40],maxZoom:15,animate:!matchMedia('(prefers-reduced-motion:reduce)').matches});
  $('detail-title').textContent=selected.name;$('detail-community').textContent=selected.community;$('detail-type').textContent=selected.typology;
  $('detail-metrics').replaceChildren();
  for(const [label,value] of [['Park polygon',`${number(selected.area_m2/10000,2)} ha`],['Mapped pathways',km(selected.pathway_m)],['Intersecting source rows',number(selected.pathway_rows)]]){const row=document.createElement('div');row.append(text('dt',label),text('dd',value));$('detail-metrics').append(row);}
  $('overlap-fill').style.width=`${Math.min(100,selected.natural_percent)}%`;
  $('overlap-note').textContent=selected.has_natural_overlap && selected.natural_m2===0 ? 'Positive geometric contact below the 0.001 m² reporting precision. Inspect full geometry before interpreting this sliver.' : `${number(selected.natural_percent,1)}% overlaps administrative natural-area polygons (${number(selected.natural_m2/10000,2)} ha).`;
  $('source-id').textContent=`Park source row: ${selected.source_row_id} · Asset: ${selected.asset_cd}`;
  $('source-hash').textContent=`Source record SHA-256: ${selected.source_sha256}`;
  $('details').classList.remove('hidden');
  document.querySelectorAll('.park-row').forEach(row=>row.classList.toggle('selected',row.dataset.id===id));
  const query=new URLSearchParams(location.search);query.set('park',id);history.replaceState(null,'',`?${query}`);
}
function style(feature){return {color:'#56998b',weight:.65,fillColor:feature.properties.natural_percent>50?'#7eaa77':'#87c9b8',fillOpacity:.4};}
function updateList(){
  const search=$('search').value.trim().toLocaleLowerCase(); const cohort=$('cohort').value;
  const results=analysis.parks.filter(p=>(`${p.name} ${p.community} ${p.asset_cd}`).toLocaleLowerCase().includes(search) && (cohort==='all'||cohort==='pathways'&&p.has_pathway_overlap||cohort==='natural'&&p.has_natural_overlap||cohort==='none'&&!p.has_pathway_overlap)).sort((a,b)=>b.pathway_m-a.pathway_m||a.name.localeCompare(b.name));
  $('result-count').textContent=`${number(results.length)} ${results.length===1?'park':'parks'}`;
  const list=$('park-list');list.replaceChildren();
  for(const p of results.slice(0,100)){const row=document.createElement('button');row.className='park-row';row.dataset.id=p.source_row_id;row.setAttribute('role','listitem');row.classList.toggle('selected',selected?.source_row_id===p.source_row_id);row.append(text('strong',p.name),text('small',p.community),text('span',km(p.pathway_m),'distance'));row.addEventListener('click',()=>choose(p.source_row_id));list.append(row);}
  if(results.length>100)list.append(text('p','Showing the first 100 by mapped length. Search to narrow the list.','empty'));
  if(!results.length)list.append(text('p','No matching park records.','empty'));
}
function quality(){
  const holder=$('quality-content');holder.replaceChildren();
  const table=document.createElement('table');const head=document.createElement('thead');const tr=document.createElement('tr');for(const label of ['Source layer','Retrieved','Accepted','Excluded'])tr.append(text('th',label));head.append(tr);table.append(head);const body=document.createElement('tbody');
  for(const [name,q] of Object.entries(analysis.quality)){const row=document.createElement('tr');for(const value of [name.replaceAll('_',' '),number(q.source_rows),number(q.accepted_rows),number(q.excluded_rows)])row.append(text('td',value));body.append(row);}table.append(body);holder.append(table);
  holder.append(text('h3','Overlapping parks change the total'),text('div',`${number(analysis.summary.sum_minus_union_m,1)} m`,'quality-number'),text('p',`Adding each park’s dissolved pathway length gives ${km(analysis.summary.sum_of_park_pathway_lengths_m)}. Dissolving all park and pathway geometry first gives ${km(analysis.summary.unique_pathway_length_inside_parks_m)}. Their difference is shared mapped linework, plus sub-metre reporting rounding.`));
  holder.append(text('h3','Excluded geometry is retained for review'));
  const tiny=analysis.parks.filter(p=>p.has_natural_overlap && p.natural_m2===0);
  holder.append(text('p',`${tiny.length} park records have positive natural-area contacts below the 0.001 m² reporting precision. They remain flagged for review, even though their rounded area is zero. Numerical contacts do not establish meaningful ecological overlap.`));
  const invalid=analysis.excluded.filter(r=>r.reason.startsWith('invalid_geometry'));
  holder.append(text('p',`${invalid.length} invalid source geometries were excluded without automatic repair. Other exclusions are non-active records. Every exclusion retains its source row ID and record hash in the analysis file.`));
  const details=document.createElement('details');details.append(text('summary','Inspect invalid source records'));const ul=document.createElement('ul');for(const row of invalid)ul.append(text('li',`${row.layer} · ${row.source_row_id} · ${row.reason}`));details.append(ul);holder.append(details);
  holder.append(text('h3','Projection and measurement'),text('p',`Full-resolution geometry is measured in EPSG:32611, WGS84 / UTM zone 11N. An independent ellipsoidal check across ${analysis.geodesic_check.sample_rows} pathway rows found a maximum relative length difference of ${number(analysis.geodesic_check.max_relative_difference*100,4)}%. Display geometry is simplified by 2 m; the GeoPackage retains full geometry.`));
  const limits=document.createElement('ul');for(const limit of analysis.limits)limits.append(text('li',limit));holder.append(limits,text('h3','Published source layers'));
  for(const [name,source] of Object.entries(analysis.sources)){const p=document.createElement('p');const a=text('a',name.replaceAll('_',' '));a.href=source.catalogue_url;a.target='_blank';a.rel='noopener';p.append(a,document.createTextNode(` · ${source.row_count.toLocaleString()} rows · publisher update ${new Date(source.publisher_updated_at*1000).toISOString().slice(0,10)}`));holder.append(p);}
  const dl=text('a','Download full analysis JSON');dl.href='/reports/analysis.json';dl.download='analysis.json';holder.append(dl);
}
async function boot(){
  const responses=await Promise.all([fetch('/reports/analysis.json'),fetch('/reports/map-data.json')]);if(responses.some(r=>!r.ok))throw Error('Report artifacts are unavailable. Run the documented build command.');[analysis,mapData]=await Promise.all(responses.map(r=>r.json()));if(analysis.build_id!==mapData.build_id)throw Error('Mixed report versions; rebuild and verify artifacts.');
  map=L.map('map',{preferCanvas:true,zoomControl:true,attributionControl:true});map.attributionControl.setPrefix(false);map.attributionControl.addAttribution('City of Calgary · Leaflet');L.control.scale({imperial:false,position:'bottomright'}).addTo(map);
  naturalLayer=L.geoJSON(mapData.layers.natural_areas,{interactive:false,style:{color:'#9ab076',weight:.4,fillColor:'#b2c78b',fillOpacity:.32}}).addTo(map);
  parksLayer=L.geoJSON(mapData.layers.parks,{style,onEachFeature(feature,layer){layersById.set(feature.properties.source_row_id,layer);layer.bindTooltip(text('span',feature.properties.name));layer.on('click',()=>choose(feature.properties.source_row_id));}}).addTo(map);
  pathsLayer=L.geoJSON(mapData.layers.pathways,{interactive:false,style:{color:'#376e79',weight:1.1,opacity:.62}}).addTo(map);
  map.fitBounds(parksLayer.getBounds(),{padding:[20,20]});
  $('source-date').textContent=`${number(analysis.summary.active_parks)} accepted active parks · snapshot ${analysis.sources.parks.retrieved_at_utc.slice(0,10)}`;
  $('search').addEventListener('input',updateList);$('cohort').addEventListener('change',updateList);
  $('paths-layer').addEventListener('change',()=>{$('paths-layer').checked?pathsLayer.addTo(map):map.removeLayer(pathsLayer);});$('natural-layer').addEventListener('change',()=>{$('natural-layer').checked?naturalLayer.addTo(map):map.removeLayer(naturalLayer);});
  $('reset-map').onclick=()=>map.fitBounds(parksLayer.getBounds(),{padding:[20,20]});$('close-details').onclick=()=>$('details').classList.add('hidden');$('show-details').onclick=()=>$('details').classList.remove('hidden');
  $('export-park').onclick=()=>selected&&exportJSON({...selected,build_id:analysis.build_id,measurement_crs:analysis.summary.measurement_crs,source:analysis.sources.parks},`park-${selected.asset_cd||'record'}.json`);
  $('quality-tab').onclick=()=>$('quality-dialog').showModal();$('close-quality').onclick=()=>$('quality-dialog').close();$('map-tab').onclick=()=>$('quality-dialog').close();
  quality();updateList();const initial=new URLSearchParams(location.search).get('park')||analysis.parks.find(p=>p.name.toUpperCase().includes('BOWNESS PARK'))?.source_row_id||analysis.parks[0].source_row_id;choose(initial,false);if(matchMedia('(max-width:750px)').matches)$('details').classList.add('hidden');
  document.body.dataset.ready='true';
}
boot().catch(error=>{$('error').hidden=false;$('error').textContent=error.message;console.error(error);});
