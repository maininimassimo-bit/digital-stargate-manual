(() => {
  const archivedPath = new URL('../data/bkl-036-f3-health-score.json', document.baseURI);
  const text = value => value == null || value === '' ? '—' : String(value);
  const domains = ['weather','dome','mount','camera','power','network','eagle_health'];
  const comparable = item => item.evidence_status==='PRESENT' &&
    item.compatibility==='COMPARABLE' && item.freshness_state==='CURRENT';
  const instant = value => typeof value==='string' &&
    /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/.test(value) &&
    Number.isFinite(Date.parse(value)) &&
    new Date(value.slice(0,10)+'T00:00:00Z').toISOString().startsWith(value.slice(0,10));
  const validArchive = archive => {
    if(archive?.schema_version!=='1.0' || archive.contract_id!=='DSG.BKL036.F3.HealthScore' ||
       archive.projection_kind!=='repository_archived_evidence' || archive.live_data_used!==false ||
       archive.source_plane!=='repository_evidence' || archive.scale!=='0-100' ||
       archive.domain_count!==domains.length || !instant(archive.evaluated_at_utc))return false;
    const {policy,publication,evidence,reasons}=archive;
    if(policy?.equal_weight!==true || policy.comparable_domain_value!==100 ||
       policy.incomplete_result!=='UNAVAILABLE' || policy.readiness_authority!=='BKL-032' ||
       policy.safety_authority!=='LOCAL_PHYSICAL_INTERLOCKS' ||
       publication?.target!=='public_digital_stargate_portal' || publication.read_only!==true ||
       publication.non_live_label!=='repository evidence / non-live / non-real-time' ||
       publication.timestamp_label!==true || publication.source_label!==true ||
       'label' in publication || 'required_signals' in archive)return false;
    if(!Array.isArray(evidence) || evidence.length!==domains.length ||
       !domains.every(domain=>evidence.some(item=>item?.domain===domain)))return false;
    if(!evidence.every(item=>
      ['PRESENT','MISSING','STALE','UNAVAILABLE','PARTIAL','CONFLICTING'].includes(item.evidence_status) &&
      ['COMPARABLE','CONTEXT_ONLY','INCOMPATIBLE','UNKNOWN'].includes(item.compatibility) &&
      ['CURRENT','STALE','UNKNOWN'].includes(item.freshness_state) &&
      typeof item.source_locator==='string' && item.source_locator.trim() &&
      (item.observed_at_utc===null ? !comparable(item) :
        instant(item.observed_at_utc) && Date.parse(item.observed_at_utc)<=Date.parse(archive.evaluated_at_utc))
    ))return false;
    const complete=evidence.every(comparable);
    if(reasons!==undefined && (!Array.isArray(reasons) || !reasons.every(reason=>typeof reason==='string') ||
       reasons.includes(complete?'ONE_OR_MORE_MANDATORY_DOMAINS_NOT_COMPARABLE':'ALL_MANDATORY_DOMAINS_COMPARABLE')))return false;
    return complete ? archive.score_status==='AVAILABLE' && archive.score===100 :
      archive.score_status==='UNAVAILABLE' && archive.score===null;
  };
  const render = score => {
    const set = (key, value) => document.querySelectorAll(`[data-bkl036-score="${key}"]`).forEach(node => { node.textContent = value; });
    set('status', score.score_status === 'AVAILABLE' && Number.isFinite(score.score) ? `✅ ${score.score}/100` : '🟡 UNAVAILABLE');
    set('timestamp', text(score.evaluated_at_utc));
    set('source', score.publication?.label || score.publication?.non_live_label || 'repository evidence / non-live / non-real-time');
    set('reason', Array.isArray(score.reasons) ? score.reasons.join(' · ') : '—');
    set('domains', score.required_signals ? `${score.required_signals.current}/${score.required_signals.total} segnali obbligatori correnti` : `${score.evidence.filter(comparable).length}/7 comparabili alla data di archivio`);
  };
  const init = () => {
    const node=document.querySelector('[data-bkl036-score="status"]');
    if(!node || node.dataset.scoreReady)return;
    node.dataset.scoreReady='true';
    const update=async()=>{
      const snapshot=node.eagleSnapshot;
      if(!snapshot)return;
      const {summary,transport,observed}=snapshot;
      if(transport==='CLOUD RUN'){
        render({
          score_status:summary.score===null?'UNAVAILABLE':'AVAILABLE',
          score:summary.score,evaluated_at_utc:observed,reasons:[summary.reason],
          required_signals:{current:summary.current,total:5},
          publication:{label:'Cloud Run relay · EAGLE30154 · live read-only'}
        });
        return;
      }
      render({score_status:'UNAVAILABLE',reasons:['LIVE_PROJECTION_UNAVAILABLE'],evidence:[]});
      try{
        const response=await fetch(archivedPath);
        if(!response.ok)throw new Error('Archive unavailable');
        const archive=await window.DSG.readProjectionJson(response);
        if(node.eagleSnapshot!==snapshot)return;
        if(!validArchive(archive))throw new Error('Invalid archived score');
        render(archive);
      }catch{
        if(node.eagleSnapshot===snapshot)render({score_status:'UNAVAILABLE',reasons:['LIVE_PROJECTION_UNAVAILABLE','ARCHIVE_UNAVAILABLE'],evidence:[]});
      }
    };
    node.addEventListener('dsg-eagle-score',update);
    update();
  };
  if (window.document$?.subscribe) window.document$.subscribe(init); else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once:true}); else init();
})();
