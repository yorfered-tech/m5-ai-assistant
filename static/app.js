const form=document.getElementById('form');
const imageInput=document.getElementById('image');
const preview=document.getElementById('filePreview');
const question=document.getElementById('question');
const chat=document.getElementById('chat');
const welcome=document.getElementById('welcome');
const send=document.getElementById('send');

imageInput.addEventListener('change',()=>{
  const f=imageInput.files[0];
  preview.hidden=!f;
  preview.textContent=f?`📎 ${f.name}`:'';
});
function addMessage(kind,text){
  welcome.style.display='none';
  const el=document.createElement('div');
  el.className=`message ${kind}`;
  const tag=document.createElement('div');
  tag.className='tag'; tag.textContent=kind==='user'?'ВЫ':'GEMINI';
  const body=document.createElement('div'); body.textContent=text;
  el.append(tag,body); chat.append(el); el.scrollIntoView({behavior:'smooth',block:'end'});
}
form.addEventListener('submit',async e=>{
  e.preventDefault();
  const file=imageInput.files[0], q=question.value.trim();
  if(!file){addMessage('ai','Сначала прикрепи фотографию задания.');return;}
  addMessage('user',`${q||'Разбери это учебное задание.'}\n📎 ${file.name}`);
  const data=new FormData();data.append('image',file);data.append('question',q);
  send.disabled=true;send.textContent='…';
  const loading=document.createElement('div');loading.className='message ai';loading.textContent='Gemini анализирует изображение…';chat.append(loading);
  try{
    const r=await fetch('/api/solve',{method:'POST',body:data});
    const result=await r.json();loading.remove();
    if(!r.ok)throw new Error(result.error||'Неизвестная ошибка');
    addMessage('ai',result.answer);
  }catch(err){loading.remove();addMessage('ai',`Не получилось выполнить запрос: ${err.message}`);}
  finally{send.disabled=false;send.textContent='↑';}
});
fetch('/api/status').then(r=>r.json()).then(s=>{
  document.getElementById('deviceStatus').textContent=s.gemini?'M5Stick: ожидает подключения':'Gemini: нет API-ключа';
}).catch(()=>document.getElementById('deviceStatus').textContent='Сервер недоступен');
