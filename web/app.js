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
  const layer=layersById.get(id); layer.setStyle({color:'#1c1a18',weight:3,fillColor:'#ffd21f',fillOpacity:.95});layer.bringToFront();if($('paths-layer').checked)pathsLayer.bringToFront();
  if(zoom)map.fitBounds(layer.getBounds(),{paddingTopLeft:[30,25],paddingBottomRight:[matchMedia('(max-width:750px)').matches?30:325,40],maxZoom:15,animate:!matchMedia('(prefers-reduced-motion:reduce)').matches});
  $('detail-title').textContent=selected.name;$('detail-community').textContent=selected.community;$('detail-type').textContent=selected.typology;
  $('detail-metrics').replaceChildren();
  for(const [label,value] of [['Size',`${number(selected.area_m2/10000,2)} ha`],['Path inside',km(selected.pathway_m)],['Pieces of path',number(selected.pathway_rows)]]){const row=document.createElement('div');row.append(text('dt',label),text('dd',value));$('detail-metrics').append(row);}
  $('overlap-fill').style.width=`${Math.min(100,selected.natural_percent)}%`;
  $('overlap-note').textContent=selected.has_natural_overlap && selected.natural_m2===0 ? 'It touches a natural area, but by less than the 0.001 m² I round to. That’s two outlines rubbing together, not real overlap.' : `${number(selected.natural_percent,1)}% of it is marked as a natural area (${number(selected.natural_m2/10000,2)} ha).`;
  $('source-id').textContent=`City record ${selected.source_row_id}, asset ${selected.asset_cd}`;
  $('source-hash').textContent=`Fingerprint ${selected.source_sha256}`;
  $('details').classList.remove('hidden');
  document.querySelectorAll('.park-row').forEach(row=>row.classList.toggle('selected',row.dataset.id===id));
  const query=new URLSearchParams(location.search);query.set('park',id);history.replaceState(null,'',`?${query}`);
}
function style(feature){return {color:'#2f7d3b',weight:.8,fillColor:feature.properties.natural_percent>50?'#5fae5a':'#9bd48f',fillOpacity:.75};}
function updateList(){
  const search=$('search').value.trim().toLocaleLowerCase(); const cohort=$('cohort').value;
  const results=analysis.parks.filter(p=>(`${p.name} ${p.community} ${p.asset_cd}`).toLocaleLowerCase().includes(search) && (cohort==='all'||cohort==='pathways'&&p.has_pathway_overlap||cohort==='natural'&&p.has_natural_overlap||cohort==='none'&&!p.has_pathway_overlap)).sort((a,b)=>b.pathway_m-a.pathway_m||a.name.localeCompare(b.name));
  $('result-count').textContent=`${number(results.length)} ${results.length===1?'park':'parks'}`;
  const list=$('park-list');list.replaceChildren();
  for(const p of results.slice(0,100)){const row=document.createElement('button');row.className='park-row';row.dataset.id=p.source_row_id;row.setAttribute('role','listitem');row.classList.toggle('selected',selected?.source_row_id===p.source_row_id);row.append(text('strong',p.name),text('small',p.community),text('span',km(p.pathway_m),'distance'));row.addEventListener('click',()=>choose(p.source_row_id));list.append(row);}
  if(results.length>100)list.append(text('p','These are the 100 with the most path. Search to find others.','empty'));
  if(!results.length)list.append(text('p','No park by that name.','empty'));
}
function quality(){
  const holder=$('quality-content');holder.replaceChildren();
  const table=document.createElement('table');const head=document.createElement('thead');const tr=document.createElement('tr');for(const label of ['','In the city’s file','Used','Left out'])tr.append(text('th',label));head.append(tr);table.append(head);const body=document.createElement('tbody');
  for(const [name,q] of Object.entries(analysis.quality)){const row=document.createElement('tr');for(const value of [name.replaceAll('_',' '),number(q.source_rows),number(q.accepted_rows),number(q.excluded_rows)])row.append(text('td',value));body.append(row);}table.append(body);holder.append(table);
  holder.append(text('h3','Some paths would be counted twice'),text('div',`${number(analysis.summary.sum_minus_union_m,1)} m`,'quality-number'),text('p',`Add up the path in every park and you get ${km(analysis.summary.sum_of_park_pathway_lengths_m)}. Count each bit of path once and it’s ${km(analysis.summary.unique_pathway_length_inside_parks_m)}. Some parks overlap, so a path can be in two at once.`));
  holder.append(text('h3','Nothing is quietly dropped'));
  const tiny=analysis.parks.filter(p=>p.has_natural_overlap && p.natural_m2===0);
  holder.append(text('p',`${tiny.length} parks touch a natural area by less than 0.001 m². They’re flagged, because that’s two outlines rubbing together and not real overlap.`));
  const invalid=analysis.excluded.filter(r=>r.reason.startsWith('invalid_geometry'));
  holder.append(text('p',`${invalid.length} shapes in the city’s files are broken, like outlines that cross themselves. I left them out instead of guessing at a fix. The rest are records the city doesn’t list as active. All of them are in the download with the reason.`));
  const details=document.createElement('details');details.append(text('summary','See the broken ones'));const ul=document.createElement('ul');for(const row of invalid)ul.append(text('li',`${row.layer.replaceAll("_"," ")}, ${row.source_row_id}: ${row.reason.replaceAll("_"," ")}`));details.append(ul);holder.append(details);
  holder.append(text('h3','How it’s measured'),text('p',`Everything is measured on a flat grid made for this part of the world (UTM zone 11N, EPSG:32611). Measuring ${analysis.geodesic_check.sample_rows} paths on the curved Earth instead changes them by at most ${number(analysis.geodesic_check.max_relative_difference*100,4)}%. The map on screen is drawn a little rougher, to within 2 metres.`));
  holder.append(text('h3','The city’s files'));
  for(const [name,source] of Object.entries(analysis.sources)){const p=document.createElement('p');const a=text('a',name.replaceAll('_',' '));a.href=source.catalogue_url;a.target='_blank';a.rel='noopener';p.append(a,document.createTextNode(`, ${source.row_count.toLocaleString()} records, last updated ${new Date(source.publisher_updated_at*1000).toISOString().slice(0,10)}`));holder.append(p);}
  const dl=text('a','Download everything');dl.href='/reports/analysis.json';dl.download='analysis.json';holder.append(dl);
}
async function boot(){
  const responses=await Promise.all([fetch('/reports/analysis.json'),fetch('/reports/map-data.json')]);if(responses.some(r=>!r.ok))throw Error('The report files are missing. Run python -m spatial_review.build.');[analysis,mapData]=await Promise.all(responses.map(r=>r.json()));if(analysis.build_id!==mapData.build_id)throw Error('The report files don’t belong together. Build them again.');
  map=L.map('map',{preferCanvas:true,zoomControl:true,attributionControl:true});map.attributionControl.setPrefix(false);map.attributionControl.addAttribution('City of Calgary, Leaflet');L.control.scale({imperial:false,position:'bottomright'}).addTo(map);
  naturalLayer=L.geoJSON(mapData.layers.natural_areas,{interactive:false,style:{color:'#8a7a3a',weight:.5,fillColor:'#d9c878',fillOpacity:.5}}).addTo(map);
  parksLayer=L.geoJSON(mapData.layers.parks,{style,onEachFeature(feature,layer){layersById.set(feature.properties.source_row_id,layer);layer.bindTooltip(text('span',feature.properties.name));layer.on('click',()=>choose(feature.properties.source_row_id));}}).addTo(map);
  pathsLayer=L.geoJSON(mapData.layers.pathways,{interactive:false,style:{color:'#c4161c',weight:1.5,opacity:.85}}).addTo(map);
  map.fitBounds(parksLayer.getBounds(),{padding:[20,20]});
  $('source-date').textContent=`${number(analysis.summary.active_parks)} parks, from the city’s map on ${new Date(analysis.sources.parks.retrieved_at_utc).toLocaleDateString("en-CA",{month:"long",day:"numeric",year:"numeric",timeZone:"UTC"})}`;
  $('search').addEventListener('input',updateList);$('cohort').addEventListener('change',updateList);
  $('paths-layer').addEventListener('change',()=>{$('paths-layer').checked?pathsLayer.addTo(map):map.removeLayer(pathsLayer);});$('natural-layer').addEventListener('change',()=>{$('natural-layer').checked?naturalLayer.addTo(map):map.removeLayer(naturalLayer);});
  $('reset-map').onclick=()=>map.fitBounds(parksLayer.getBounds(),{padding:[20,20]});$('close-details').onclick=()=>$('details').classList.add('hidden');$('show-details').onclick=()=>$('details').classList.remove('hidden');
  $('export-park').onclick=()=>selected&&exportJSON({...selected,build_id:analysis.build_id,measurement_crs:analysis.summary.measurement_crs,source:analysis.sources.parks},`park-${selected.asset_cd||'record'}.json`);
  $('quality-tab').onclick=()=>$('quality-dialog').showModal();$('close-quality').onclick=()=>$('quality-dialog').close();$('map-tab').onclick=()=>$('quality-dialog').close();
  quality();updateList();const initial=new URLSearchParams(location.search).get('park')||analysis.parks.find(p=>p.name.toUpperCase().includes('BOWNESS PARK'))?.source_row_id||analysis.parks[0].source_row_id;choose(initial,false);if(matchMedia('(max-width:750px)').matches)$('details').classList.add('hidden');
  document.body.dataset.ready='true';
}
boot().catch(error=>{$('error').hidden=false;$('error').textContent=error.message;console.error(error);});
