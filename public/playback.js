// Official TikTok messages only. Readiness is not playback.
function trackTikTok(frame,notify,clock=()=>performance.now()){
 let playing=false,start=null,last=null,elapsed=0,passed=false
 const origin='https://www.tiktok.com'
 const reset=()=>{last=null;start=null;elapsed=0}
 function receive(e){
  if(e.origin!==origin||!frame.contentWindow||e.source!==frame.contentWindow)return
  const msg=e.data
  if(msg?.['x-tiktok-player']!==true)return
  const v=msg.value
  switch(msg.type){
   case 'onPlayerReady':notify('ready');break
   case 'onImageChange':if(Number.isInteger(v))notify('image',v);break
   case 'onPlayerError':playing=false;reset();notify('error',Number(v?.errorCode)||0);break
   case 'onStateChange':
    playing=v===1
    if(!playing)reset()
    if(v===3)notify('buffering')
    if(v===1)notify('playing')
    break
   case 'onCurrentTime':{
    const t=v?.currentTime,now=clock()
    if(!playing||passed||!Number.isFinite(t)||t<0)return
    if(last===null||t<last||t-last>(now-start)/1000+0.65)elapsed=0
    else elapsed+=Math.min(t-last,(now-start)/1000+0.1)
    last=t;start=now
    if(elapsed>=2){passed=true;notify('verified')}
   }
  }
 }
 window.addEventListener('message',receive)
 return ()=>window.removeEventListener('message',receive)
}

// Local media stays in this tab. The selected File is never serialized or sent.
let lastLocal=null,playerCooldown=0
function monitorOriginal(dlg,id,scopeKey){
 const label=dlg.querySelector('.playerhead small')
 const slot=dlg.querySelector('iframe'),footer=dlg.querySelector('.playerfoot .row')
 const local=document.createElement('button')
 local.className='action';local.textContent='Из файла'
 const picker=document.createElement('input')
 picker.type='file';picker.accept='video/mp4,video/webm,video/quicktime'
 let url='',timer,stop=()=>{},disposed=false,confirmed=false
 const release=()=>{
  clearTimeout(timer);stop()
  if(url){URL.revokeObjectURL(url);url=''}
 }
 const failed=text=>{
  if(disposed)return
  clearTimeout(timer)
  label.textContent=text
  if(!local.isConnected)footer.append(local)
 }
 const showFile=file=>{
  if(disposed||!file)return
  if(!file.size||!/^video\/(mp4|webm|quicktime)$/i.test(file.type))return failed('Выбери видео MP4 или WebM')
  release()
  const v=document.createElement('video')
  v.controls=true;v.playsInline=true;v.preload='metadata'
  v.style.cssText='height:calc(100% - 150px);margin-top:72px;object-fit:contain;touch-action:auto'
  v.onerror=()=>{lastLocal=null;failed('Файл не читается')}
  v.onloadedmetadata=()=>{
   if(disposed||!v.isConnected)return
   if(!v.videoWidth){lastLocal=null;return failed('Нет видеодорожки')}
   lastLocal={id,scopeKey,file}
  }
  dlg.querySelector('iframe,video').replaceWith(v)
  label.textContent='Файл с устройства'
  url=URL.createObjectURL(file);v.src=url
 }
 local.onclick=()=>picker.click()
 picker.onchange=()=>showFile(picker.files[0])
 if(lastLocal?.id===id&&lastLocal.scopeKey===scopeKey)showFile(lastLocal.file)
 else if(Date.now()<playerCooldown)failed('Лимит TikTok · попробуй позже')
 else {
  stop=trackTikTok(slot,(state,code)=>{
   if(disposed)return
   if(state==='error'){
    if(code===2005)playerCooldown=Date.now()+60000
    failed(code===2005?'Лимит TikTok · попробуй позже':code===1001?'Нет доступа к публикации':'Ошибка плеера · '+code)
   }else if(state==='ready'||state==='image')clearTimeout(timer)
   else if(state==='verified'&&!confirmed){
    confirmed=true
    dlg.dataset.playback='verified'
   }
  })
  timer=setTimeout(()=>failed('Плеер не отвечает'),20000)
  slot.src='https://www.tiktok.com/player/v1/'+id+'?autoplay=0&music_info=0&description=0'
 }
 return ()=>{disposed=true;release();delete dlg.dataset.playback}
}
