"""Conservative, inspectable compatibility advice; no semantic certainty claims."""
def assess(parts, estimates, recipe):
    warnings=[]
    if recipe.get('extend_loop'):
        warnings.append('The render will repeat the chosen region only if it fits every layer. Check the joins for repeated attacks and phrase breaks.')
    if any(p.get('delay_seconds') for p in parts):
        warnings.append('Manually detached layers will use their own offsets. Listen for timing against the other parts.')
    anchor=recipe.get('timing_anchor') or next((p['sound_id'] for p in parts if p['name']=='drums'),parts[0]['sound_id'])
    harmonic=recipe.get('harmonic_anchor') or next((p['sound_id'] for p in parts if p['name'] not in ('drums','percussion')),parts[0]['sound_id'])
    corrected={}
    for id,a in estimates.items():
        a=dict(a);a['bpm']=recipe.get('bpm',{}).get(id,a['bpm'])*recipe.get('time_factors',{}).get(id,1)
        correction=recipe.get('keys',{}).get(id)
        if correction:
            a.update(key=correction['tonic'],mode=correction['mode'],key_confidence=1.,user_corrected=True,key_label=['C','C#','D','Eb','E','F','F#','G','Ab','A','Bb','B'][correction['tonic']]+' '+correction['mode'])
        corrected[id]=a
    limit={'close':.05,'balanced':.15,'creative':.25}[recipe['mode']]; rows=[]
    for p in parts:
        a=corrected[p['sound_id']]; base=corrected[anchor]; alternatives=[base['bpm']/(max(a['bpm'],1e-9)*v) for v in (.5,1,2)]
        ratio=alternatives[1] if p['sound_id'] in recipe.get('time_factors',{}) or anchor in recipe.get('time_factors',{}) else min(alternatives,key=lambda x:abs(x-1)); reasons=[]
        if a.get('beat') is None: reasons.append('JamJar could not find a reliable beat sequence. Use a manual offset and audition a short section.')
        if abs(ratio-1)>limit: reasons.append('Tempo difference exceeds this mode’s limit. Try half or double time if appropriate, or choose another source.')
        category='residual' if p.get('residual') else 'percussive' if p['name'].lower() in ('drums','percussion') else 'pitched'
        if category=='residual': reasons.append('The residual may duplicate other instruments. Audition it alone, then mute it to compare.')
        if p.get('silent'): reasons.append('This layer is very quiet and may not contribute an audible instrument.')
        if category!='percussive':
            if a['key_confidence']<.7: reasons.append('The key estimate is uncertain, so automatic pitch changes are disabled.')
            if a['mode']!=corrected[harmonic]['mode']: reasons.append('Major/minor estimates differ; transposition alone cannot repair harmony.')
        rows.append(dict(source=p['sound_id'],layer=p['name'],category=category,estimated=estimates[p['sound_id']],corrected=a,
                         tempo_alternatives=alternatives,proposed_tempo_ratio=ratio,duration=p.get('duration'),key_ambiguity='Uncalibrated profile correlation; multiple keys can fit.',beat_confidence='unverified',downbeat_confidence='unknown',warnings=reasons))
        warnings.extend(p['name']+': '+r for r in reasons)
    close_tempos=all(a['bpm']>0 and abs(a['bpm']/max(corrected[anchor]['bpm'],1)-1)<.05 for a in corrected.values())
    repeat_seconds=recipe.get('region_seconds')
    beat_seconds=60/max(corrected[anchor]['bpm'],1)
    if (recipe.get('extend_loop') and repeat_seconds and repeat_seconds < (recipe.get('target_duration_seconds') or 15)
            and corrected[anchor].get('beat') is not None):
        beats=repeat_seconds/beat_seconds
        nearest_seconds=round(beats)*beat_seconds
        if abs(beats-round(beats))>=.25 and nearest_seconds>=3:
            warnings.append(f'This region spans about {beats:.2f} beats at the timing leader’s tempo. Try {nearest_seconds:.2f} s and audition the join.')
    phrase_note=('Sources are close in tempo, but phrase alignment is unverified. Try a different region or adjust Desync.'
                 if close_tempos else 'Audition a short region to check the groove. Tempo and key estimates cannot establish phrase or chord compatibility.')
    tracked = [estimate.get('beat') for estimate in corrected.values()]
    if close_tempos and len(tracked)>1 and all(beat is not None for beat in tracked):
        spread = max(tracked)-min(tracked)
        if spread>=.75*beat_seconds:
            phrase_note = (f'First tracked beats are {spread:.2f} seconds apart. They may mark different beats in the phrase. '
                           'Audition a short region and adjust Desync if the attacks clash.')
    return dict(layers=rows,warnings=list(dict.fromkeys(warnings)),timing_anchor=anchor,harmonic_anchor=harmonic,
                same_source_groups={id:[p['name'] for p in parts if p['sound_id']==id] for id in estimates},
                duration_difference=max((p.get('duration',0) for p in parts),default=0)-min((p.get('duration',0) for p in parts),default=0),
                phrase_compatibility=phrase_note,separation_quality='Listen to estimated stems for bleed before combining.')
