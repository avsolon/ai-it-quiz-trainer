const $ = (s) => document.querySelector(s);
const state = {
  count: 10, categories: [], questions: [], sessionId: null, index: 0,
  correct: 0, wrong: 0, answered: 0, currentAnswered: false, lastResult: null,
  categoryNames: {
    llm:"LLM и нейросети", rag:"RAG, Embeddings и Vector DB", prompt:"Prompt Engineering",
    agents:"AI Agents и автоматизация", history:"История ИИ и IT",
    ai_creative:"ИИ в искусстве, музыке, кино и бизнесе", it:"Программирование, сети и БД",
    logic:"Юмор, логика и подвохи"
  }
};

async function api(url, options={}) {
  const response = await fetch(url, {headers:{"Content-Type":"application/json"}, ...options});
  const data = await response.json().catch(()=>({detail:"Не удалось прочитать ответ сервера"}));
  if (!response.ok) throw new Error(data.detail || "Ошибка запроса");
  return data;
}
function showView(name) {
  document.querySelectorAll(".view").forEach(v=>v.classList.remove("active"));
  $(`#${name}-view`).classList.add("active");
  window.scrollTo({top:0,behavior:"smooth"});
}
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("quiz-theme",theme);
  $("#theme-toggle").textContent = theme === "dark" ? "☼" : "☾";
}
function renderCategories(items) {
  const wrap=$("#category-list");
  wrap.innerHTML = `<label class="category-option"><input type="checkbox" value="__all" checked><span>Все категории</span><small>${items.reduce((a,x)=>a+x.count,0)}</small></label>`+
    items.map(x=>`<label class="category-option"><input type="checkbox" value="${x.id}"><span>${state.categoryNames[x.id]||x.id}</span><small>${x.count}</small></label>`).join("");
  const all=wrap.querySelector('[value="__all"]');
  const others=[...wrap.querySelectorAll('input:not([value="__all"])')];
  all.addEventListener("change",()=>{others.forEach(x=>x.checked=false)});
  others.forEach(x=>x.addEventListener("change",()=>{if(x.checked)all.checked=false;if(!others.some(y=>y.checked))all.checked=true}));
}
async function loadHome() {
  const [categories,stats]=await Promise.all([api("/api/categories"),api("/api/stats")]);
  renderCategories(categories);
  $("#bank-counter").textContent=`${stats.question_bank} вопросов`;
  $("#stat-bank").textContent=stats.question_bank;
  $("#stat-accuracy").textContent=`${stats.accuracy}%`;
}
function selectedCategories() {
  const checked=[...$("#category-list").querySelectorAll('input:checked')].map(x=>x.value);
  return checked.includes("__all")?[]:checked;
}
async function startQuiz() {
  $("#setup-error").textContent="";
  try {
    const data=await api("/api/quizzes",{method:"POST",body:JSON.stringify({
      count:state.count,difficulty:$("#difficulty").value,categories:selectedCategories(),
      include_seen:$("#include-seen").checked,mode:$("#quiz-mode").value
    })});
    state.sessionId=data.session_id;state.questions=data.questions;state.index=0;
    state.correct=0;state.wrong=0;state.answered=0;state.currentAnswered=false;
    $("#quiz-mode-label").textContent=$("#quiz-mode option:checked").textContent.toUpperCase();
    showView("quiz");renderQuestion();
  } catch(e) { $("#setup-error").textContent=e.message; }
}
function renderQuestion() {
  const q=state.questions[state.index];
  state.currentAnswered=false;
  $("#question-category").textContent=(state.categoryNames[q.category]||q.category).toUpperCase();
  $("#question-difficulty").textContent=q.difficulty.toUpperCase();
  $("#question-text").textContent=q.question;
  $("#question-number").textContent=`ВОПРОС ${state.index+1}`;
  $("#quiz-counter").textContent=`${String(state.index+1).padStart(2,"0")} / ${String(state.questions.length).padStart(2,"0")}`;
  $("#progress-bar").style.width=`${state.index/state.questions.length*100}%`;
  $("#progress-percent").textContent=`${Math.round(state.index/state.questions.length*100)}%`;
  $("#live-correct").textContent=state.correct;$("#live-wrong").textContent=state.wrong;
  $("#answer-feedback").hidden=true;$("#answer-feedback").innerHTML="";
  $("#next-question").disabled=true;
  $("#next-question").textContent=state.index===state.questions.length-1?"Завершить квиз →":"Следующий вопрос →";
  $("#answer-options").innerHTML=q.options.map(o=>`<button class="answer-option" data-option="${o.id}"><span class="option-letter">${o.id}</span><span>${escapeHtml(o.text)}</span></button>`).join("");
  $("#answer-options").querySelectorAll("button").forEach(btn=>btn.addEventListener("click",()=>submitAnswer(btn.dataset.option)));
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function submitAnswer(option) {
  if(state.currentAnswered)return;
  state.currentAnswered=true;
  const q=state.questions[state.index];
  const buttons=[...$("#answer-options").querySelectorAll("button")];
  buttons.forEach(b=>b.disabled=true);
  try {
    const result=await api(`/api/quizzes/${state.sessionId}/answer`,{method:"POST",body:JSON.stringify({question_id:q.id,selected_option:option})});
    state.lastResult=result;state.answered++;
    if(result.is_correct)state.correct++;else state.wrong++;
    buttons.forEach(b=>{if(b.dataset.option===result.correct_answer)b.classList.add("correct");else if(b.dataset.option===option)b.classList.add("incorrect")});
    const selectedExplanation=result.is_correct?"Верно! Отличный ответ.":(result.wrong_answers_explanation[option]||"Этот вариант неверен.");
    const source=result.source?.url?`<a class="feedback-source" href="${escapeHtml(result.source.url)}" target="_blank" rel="noopener noreferrer">Источник: ${escapeHtml(result.source.title||"Подробнее")} ↗</a>`:"";
    $("#answer-feedback").innerHTML=`<div class="feedback-title ${result.is_correct?"good":"bad"}">${result.is_correct?"✓ Правильно":"✕ Не совсем"}</div><div>${escapeHtml(selectedExplanation)}</div><p>${escapeHtml(result.explanation)}</p><div class="feedback-fact"><strong>Интересный факт:</strong> ${escapeHtml(result.interesting_fact||"")}</div>${source}`;
    $("#answer-feedback").hidden=false;
    $("#live-correct").textContent=state.correct;$("#live-wrong").textContent=state.wrong;
    $("#next-question").disabled=false;
  } catch(e) {
    state.currentAnswered=false;buttons.forEach(b=>b.disabled=false);
    $("#answer-feedback").hidden=false;$("#answer-feedback").textContent=e.message;
  }
}
async function nextQuestion() {
  if(state.index<state.questions.length-1){state.index++;renderQuestion();}
  else await finishQuiz();
}
async function finishQuiz() {
  try {
    const result=await api(`/api/quizzes/${state.sessionId}/finish`,{method:"POST",body:"{}"});
    $("#result-score").textContent=`${result.accuracy}%`;
    $("#score-ring").style.borderColor=result.accuracy>=70?"var(--good)":result.accuracy>=40?"var(--accent)":"var(--bad)";
    $("#result-correct").textContent=result.correct;$("#result-wrong").textContent=result.wrong;$("#result-skipped").textContent=result.skipped;
    $("#result-title").textContent=result.accuracy>=85?"Великолепно!":result.accuracy>=60?"Хороший результат!":"Есть куда расти!";
    $("#result-subtitle").textContent=`Ты ответил на ${result.answered} из ${result.total} вопросов.`;
    $("#result-review").innerHTML=result.details.map((d,i)=>{
      const q=d.question;const chosen=q.options.find(o=>o.id===d.selected_option);
      const correct=q.options.find(o=>o.id===q.correct_answer);
      return `<article class="panel review-card"><div class="review-status ${d.is_correct?"good":"bad"}">${d.skipped?"ПРОПУЩЕНО":d.is_correct?"ВЕРНО":"ОШИБКА"} · ВОПРОС ${i+1}</div><h3>${escapeHtml(q.question)}</h3><p><strong>Правильный ответ:</strong> ${escapeHtml(correct?.text||"")}</p>${chosen&&!d.is_correct?`<p><strong>Твой ответ:</strong> ${escapeHtml(chosen.text)}</p>`:""}<p>${escapeHtml(q.explanation)}</p><p><strong>Факт:</strong> ${escapeHtml(q.interesting_fact||"")}</p></article>`;
    }).join("");
    showView("results");await loadHome();
  } catch(e) { alert(e.message); }
}
async function showStats() {
  const s=await api("/api/stats");
  $("#s-bank").textContent=s.question_bank;$("#s-answered").textContent=s.answered;
  $("#s-correct").textContent=s.correct;$("#s-accuracy").textContent=`${s.accuracy}%`;
  $("#s-quizzes").textContent=s.completed_quizzes;$("#s-favorites").textContent=s.favorites;
  showView("stats");
}
document.querySelectorAll("#count-options button").forEach(b=>b.addEventListener("click",()=>{
  state.count=Number(b.dataset.count);document.querySelectorAll("#count-options button").forEach(x=>x.classList.toggle("selected",x===b));
}));
$("#start-quiz").addEventListener("click",startQuiz);
$("#next-question").addEventListener("click",nextQuestion);
$("#quit-quiz").addEventListener("click",async()=>{if(confirm("Завершить текущий квиз? Ответы, которые уже даны, сохранятся."))await finishQuiz()});
$("#back-home").addEventListener("click",()=>{showView("home");loadHome()});
$("#open-stats").addEventListener("click",showStats);$("#stats-home").addEventListener("click",()=>showView("home"));
$("#theme-toggle").addEventListener("click",()=>setTheme(document.documentElement.dataset.theme==="dark"?"light":"dark"));
setTheme(localStorage.getItem("quiz-theme")||"dark");
loadHome().catch(e=>{$("#bank-counter").textContent="Ошибка загрузки";$("#setup-error").textContent=e.message;});
