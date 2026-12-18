(() => {
  const archivedPath = new URL('../data/bkl-036-f3-health-score.json', document.baseURI);
  const text = value => value == null || value === '' ? '—' : String(value);
  const render = score => {
    const set = (key, value) => document.querySelectorAll(`[data-bkl036-score="${key}"]`).forEach(node => { node.textContent = value; });
    set('status', score.score_status === 'AVAILABLE' && Number.isFinite(score.score) ? `✅ ${score.score}/100` : '🟡 UNAVAILABLE');
    set('timestamp', text(score.evaluated_at_utc));
    set('source', score.publication?.label || score.publication?.non_live_label || 'repository evidence / non-live / non-real-time');
    set('reason', Array.isArray(score.reasons) ? score.reasons.join(' · ') : '—');
    set('domains', score.required_signals ? `${score.required_signals.current}/${score.required_signals.total} segnali obbligatori correnti` : `${score.evidence.filter(item => item.compatibility === 'COMPARABLE' && item.freshness_state === 'CURRENT').length}/7 comparabili alla data di archivio`);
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
        if(!response.ok)return;
        const archive=await response.json();
        if(node.eagleSnapshot===snapshot && archive.live_data_used===false &&
           archive.projection_kind==='repository_archived_evidence')render(archive);
      }catch{ /* Keep the unavailable state. */ }
    };
    node.addEventListener('dsg-eagle-score',update);
    update();
  };
  if (window.document$?.subscribe) window.document$.subscribe(init); else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once:true}); else init();
})();
