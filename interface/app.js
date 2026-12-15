const API = 'http://127.0.0.1:8000';
let sessionId = 'pth_test_' + Date.now();
let currentImage = null;
let isRecording = false;
let recognition = null;
let forceWhisper = false;

// ── API CHECK ─────────────────────────────────────────────
async function checkAPI() {
    try {
        await fetch(API + '/');
        setStatus(true);
        await demarrer();
    } catch(e) {
        setStatus(false);
        addMsg('npc', 'Lance dans le terminal : python -m uvicorn api.main:app --reload --port 8000');
    }
}

function setStatus(ok) {
    document.getElementById('api-dot').className = 'dot ' + (ok ? 'dot-green' : 'dot-red');
    document.getElementById('api-status').textContent = ok ? 'API connectée' : 'API non connectée';
}

// ── SESSION ───────────────────────────────────────────────
async function demarrer() {
    try {
        const r = await fetch(API + '/demarrer', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({session_id: sessionId})
        });
        const d = await r.json();
        if (d.reponse) {
            updateMetrics(d.reponse);
            addMsg('npc', d.reponse.message || d.reponse.message_npc || 'Bienvenue dans la simulation PTH !');
        }
    } catch(e) {}
}

async function resetSession() {
    window.speechSynthesis.cancel();
    cacherImageOutil();
    cacherScoreFinal();
    sessionId = 'pth_test_' + Date.now();

    document.getElementById('chat-area').innerHTML = '';
    document.getElementById('v-etape').textContent = '—';
    document.getElementById('v-conf-etape-txt').textContent = '—';
    document.getElementById('v-conf-etape-bar').style.width = '0%';
    document.getElementById('v-outil').textContent = '—';
    document.getElementById('v-conf-outil-txt').textContent = '—';
    document.getElementById('v-conf-outil-bar').style.width = '0%';
    document.getElementById('all-tools-container').style.display = 'none';
    document.getElementById('m-etape').textContent = '—';
    document.getElementById('m-etape-nom').textContent = '';
    document.getElementById('m-prog').textContent = '0%';
    document.getElementById('prog-fill').style.width = '0%';
    document.getElementById('m-errors').textContent = '0';
    document.getElementById('m-comp').textContent = '0';
    document.getElementById('preview').style.display = 'none';
    document.getElementById('upload-zone').style.display = 'block';
    document.getElementById('analyze-btn').style.display = 'none';
    document.getElementById('change-btn').style.display = 'none';
    document.getElementById('outils-requis').innerHTML = '<span style="font-size:12px;color:#999;">—</span>';
    document.getElementById('etapes-comp').textContent = 'Aucune';
    document.getElementById('mic-status').textContent = '';
    document.getElementById('mic-status').className = 'mic-status';
    currentImage = null;

    await demarrer();
}

// ── CHAT ──────────────────────────────────────────────────
async function sendMsg(text) {
    const input = document.getElementById('msg-input');
    const msg = text || input.value.trim();
    if (!msg) return;
    input.value = '';
    addMsg('user', msg);

    try {
        const r = await fetch(API + '/interagir', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({session_id: sessionId, input_utilisateur: msg})
        });
        const d = await r.json();
        if (d.reponse) {
            addMsg('npc', d.reponse.message || d.reponse.message_npc || '...');
            updateMetrics(d.reponse);
            if (d.reponse.message_type === 'fin') {
                afficherScoreFinal(d.reponse);
            }
        }
        if (d.image_outil) {
            afficherImageOutil(d.image_outil, d.reponse.outil_donne);
        } else {
            cacherImageOutil();
        }
    } catch(e) {
        addMsg('npc', 'Erreur de connexion à l\'API.');
    }
}

// ── TTS ───────────────────────────────────────────────────
function parler(texte) {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const textePropre = texte
        .replace(/[\u{1F300}-\u{1F9FF}]/gu, '')
        .replace(/[✅❌🎉👏💯💪🎯🏥💉🦴🔍⚠️]/g, '')
        .replace(/(\d+)\s*\/\s*(\d+)/g, '$1 sur $2')
        .trim();
    if (!textePropre) return;
    const utterance  = new SpeechSynthesisUtterance(textePropre);
    utterance.lang   = 'fr-FR';
    utterance.rate   = 0.9;
    utterance.pitch  = 1.0;
    utterance.volume = 1.0;
    const setVoix = () => {
        const voix = window.speechSynthesis.getVoices()
            .find(v => v.lang === 'fr-FR' || v.lang.startsWith('fr'));
        if (voix) utterance.voice = voix;
        window.speechSynthesis.speak(utterance);
    };
    if (window.speechSynthesis.getVoices().length > 0) {
        setVoix();
    } else {
        window.speechSynthesis.onvoiceschanged = setVoix;
    }
}

// ── MESSAGES ──────────────────────────────────────────────
function addMsg(who, text) {
    const area = document.getElementById('chat-area');
    const div  = document.createElement('div');
    div.className = 'msg msg-' + who;
    div.innerHTML =
        '<div class="msg-avatar av-' + who + '">' +
        (who === 'npc' ? 'NPC' : 'Vous') + '</div>' +
        '<div class="bubble bubble-' + who + '">' + text + '</div>';
    area.appendChild(div);
    area.scrollTop = area.scrollHeight;
    if (who === 'npc') parler(text);
}

// ── MESSAGE YOLOV8 ────────────────────────────────────────
function addMsgYolo(nomEtape, confiance) {
    const area = document.getElementById('chat-area');
    const div  = document.createElement('div');
    div.className = 'msg';
    div.innerHTML =
        '<div class="msg-avatar" style="' +
        'background:#dbeafe;color:#1e40af;' +
        'font-size:8px;font-weight:700;' +
        'width:28px;height:28px;border-radius:50%;' +
        'flex-shrink:0;display:flex;' +
        'align-items:center;justify-content:center;' +
        'margin-top:2px">YOLO</div>' +
        '<div class="bubble bubble-npc" style="' +
        'background:#eff6ff;' +
        'border-left:3px solid #378ADD;' +
        'color:#1e3a5f;font-size:13px">' +
        '<span style="font-weight:600;color:#378ADD">' +
        'YOLOv8 detecte :</span> ' + nomEtape +
        '<br><span style="font-size:11px;color:#888">' +
        'Confiance : ' + confiance.toFixed(1) + '% — ' +
        'Envoi automatique a l\'agent...</span>' +
        '</div>';
    area.appendChild(div);
    area.scrollTop = area.scrollHeight;
}

// ── IMAGE OUTIL ───────────────────────────────────────────
function afficherImageOutil(imageUrl, outilId) {
    let container = document.getElementById('outil-image-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'outil-image-container';
        container.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: white;
            border: 2px solid #1D9E75;
            border-radius: 12px;
            padding: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
            z-index: 1000;
            text-align: center;
            max-width: 200px;
        `;
        document.body.appendChild(container);
    }
    const nom = outilId
        ? outilId.replace('tool_', '').replace(/_/g, ' ')
        : 'Outil';
    container.innerHTML = `
        <div style="font-size:11px;font-weight:600;
                    color:#1D9E75;margin-bottom:8px;
                    text-transform:uppercase;
                    letter-spacing:0.05em;">
            Infirmier vous donne :
        </div>
        <img src="${imageUrl}" alt="${nom}"
            style="width:160px;height:160px;
                   object-fit:contain;border-radius:8px;
                   background:#f8f9fa;
                   border:1px solid #e0e0e0;"
            onerror="this.style.display='none'">
        <div style="font-size:14px;font-weight:600;
                    color:#1a1a1a;margin-top:10px;
                    text-transform:capitalize;">
            ${nom}
        </div>
        <button onclick="cacherImageOutil()"
            style="margin-top:10px;padding:5px 16px;
                   border-radius:6px;
                   border:1px solid #d0d0d0;
                   background:#fff;cursor:pointer;
                   font-size:12px;color:#666;width:100%;">
            Fermer
        </button>
    `;
    container.style.display = 'block';
    setTimeout(() => cacherImageOutil(), 8000);
}

function cacherImageOutil() {
    const container = document.getElementById('outil-image-container');
    if (container) container.style.display = 'none';
}

// ── SCORE FINAL ───────────────────────────────────────────
function afficherScoreFinal(reponse) {
    const score   = reponse.score_final  || 0;
    const note    = reponse.note_finale  || '—';
    const detail  = reponse.score_detail || {};
    const emoji   = score >= 90 ? '🏆' :
                    score >= 75 ? '⭐' :
                    score >= 60 ? '✅' : '⚠️';
    const couleur = score >= 90 ? '#1D9E75' :
                    score >= 75 ? '#F39C12' :
                    score >= 60 ? '#3498DB' : '#E74C3C';

    let modal = document.getElementById('score-modal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'score-modal';
        modal.style.cssText = `
            position: fixed;
            top: 50%;left: 50%;
            transform: translate(-50%, -50%);
            background: white;
            border: 3px solid ${couleur};
            border-radius: 20px;
            padding: 35px 40px;
            z-index: 9999;
            text-align: center;
            min-width: 400px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.35);
            font-family: Arial, sans-serif;
        `;
        document.body.appendChild(modal);
    }
    modal.style.borderColor = couleur;
    modal.innerHTML = `
        <div style="font-size:60px;margin-bottom:8px;line-height:1">${emoji}</div>
        <h2 style="color:${couleur};margin:0 0 5px 0;
                   font-size:20px;font-weight:700">
            Opération PTH Terminée !
        </h2>
        <p style="color:#999;font-size:13px;margin:0 0 15px 0">
            Félicitations pour avoir complété la simulation
        </p>
        <div style="background:${couleur}15;border-radius:12px;
                    padding:20px;margin-bottom:15px">
            <div style="font-size:80px;font-weight:900;
                        color:${couleur};line-height:1">
                ${score}
            </div>
            <div style="font-size:16px;color:#666;margin-bottom:8px">
                / 100 points
            </div>
            <div style="display:inline-block;background:${couleur};
                        color:white;font-size:22px;font-weight:700;
                        padding:6px 24px;border-radius:20px">
                Note : ${note}
            </div>
        </div>
        <table style="width:100%;font-size:13px;
                      color:#555;border-collapse:collapse;
                      margin-bottom:15px">
            <tr style="background:#f8f8f8">
                <td style="padding:8px 12px;text-align:left">
                    📈 Score Progression
                </td>
                <td style="padding:8px 12px;text-align:right;
                           font-weight:700;color:#2C3E50">
                    ${detail.score_progression || 0}
                    <span style="color:#999;font-weight:400">/40</span>
                </td>
            </tr>
            <tr>
                <td style="padding:8px 12px;text-align:left">
                    🎯 Score Précision
                </td>
                <td style="padding:8px 12px;text-align:right;
                           font-weight:700;color:#2C3E50">
                    ${detail.score_precision || 0}
                    <span style="color:#999;font-weight:400">/40</span>
                </td>
            </tr>
            <tr style="background:#f8f8f8">
                <td style="padding:8px 12px;text-align:left">
                    ⏱️ Score Temps
                </td>
                <td style="padding:8px 12px;text-align:right;
                           font-weight:700;color:#2C3E50">
                    ${detail.score_temps || 0}
                    <span style="color:#999;font-weight:400">/20</span>
                </td>
            </tr>
            <tr>
                <td style="padding:8px 12px;text-align:left">
                    ✅ Étapes complétées
                </td>
                <td style="padding:8px 12px;text-align:right;
                           font-weight:700;color:#2C3E50">
                    ${detail.nb_etapes || 22}
                    <span style="color:#999;font-weight:400">/22</span>
                </td>
            </tr>
            <tr style="background:#f8f8f8">
                <td style="padding:8px 12px;text-align:left">
                    ⚠️ Erreurs commises
                </td>
                <td style="padding:8px 12px;text-align:right;
                           font-weight:700;
                           color:${(detail.nb_erreurs||0)===0
                               ? '#1D9E75' : '#E74C3C'}">
                    ${detail.nb_erreurs || 0}
                </td>
            </tr>
            <tr>
                <td style="padding:8px 12px;text-align:left">
                    🕐 Durée totale
                </td>
                <td style="padding:8px 12px;text-align:right;
                           font-weight:700;color:#2C3E50">
                    ${detail.duree_minutes || 0} min
                </td>
            </tr>
        </table>
        <div style="display:flex;gap:10px">
            <button onclick="resetSession()"
                style="flex:1;padding:12px;border-radius:10px;
                       border:2px solid ${couleur};background:white;
                       color:${couleur};font-size:14px;cursor:pointer;
                       font-weight:700">
                🔄 Recommencer
            </button>
            <button onclick="cacherScoreFinal()"
                style="flex:1;padding:12px;border-radius:10px;
                       border:none;background:${couleur};
                       color:white;font-size:14px;cursor:pointer;
                       font-weight:700">
                Fermer
            </button>
        </div>
    `;
    modal.style.display = 'block';
}

function cacherScoreFinal() {
    const modal = document.getElementById('score-modal');
    if (modal) modal.style.display = 'none';
}

// ── VISION ────────────────────────────────────────────────
function handleImage(input) {
    if (!input.files[0]) return;
    const file = input.files[0];
    const preview = document.getElementById('preview');
    preview.src = URL.createObjectURL(file);
    preview.style.display = 'block';
    document.getElementById('upload-zone').style.display = 'none';
    document.getElementById('analyze-btn').style.display = 'flex';
    document.getElementById('change-btn').style.display = 'flex';
    const reader = new FileReader();
    reader.onload = (e) => {
        currentImage = e.target.result.split(',')[1];
    };
    reader.readAsDataURL(file);
}

function changeImage() {
    document.getElementById('preview').style.display = 'none';
    document.getElementById('upload-zone').style.display = 'block';
    document.getElementById('analyze-btn').style.display = 'none';
    document.getElementById('change-btn').style.display = 'none';
    document.getElementById('img-input').value = '';
    currentImage = null;
    document.getElementById('v-etape').textContent = '—';
    document.getElementById('v-conf-etape-txt').textContent = '—';
    document.getElementById('v-conf-etape-bar').style.width = '0%';
    document.getElementById('v-outil').textContent = '—';
    document.getElementById('v-conf-outil-txt').textContent = '—';
    document.getElementById('v-conf-outil-bar').style.width = '0%';
    document.getElementById('all-tools-container').style.display = 'none';
}

async function analyzeImage() {
    if (!currentImage) return;

    const btn = document.getElementById('analyze-btn');
    btn.textContent = 'Analyse en cours...';
    btn.disabled = true;

    document.getElementById('v-etape').textContent = 'Analyse...';
    document.getElementById('v-outil').textContent = 'Analyse...';

    try {
        const r = await fetch(API + '/interagir_image', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                session_id:   sessionId,
                image_base64: currentImage,
                input_texte:  null
            })
        });
        const d = await r.json();
        const v = d.vision || {};

        const etape  = v.etape_detectee || null;
        const confE  = parseFloat(v.confiance_etape || v.confiance || 0);
        const outil  = v.outil_detecte  || null;
        const confO  = parseFloat(v.confiance_outil || 0);
        const outils = v.tous_les_outils || [];

        document.getElementById('v-etape').textContent = etape
            ? etape.replace('ETAPE_', 'Etape ').replace(/_/g, ' ')
            : 'Non détectée';
        document.getElementById('v-etape').className =
            'result-value ' + (etape ? 'success' : 'muted');
        document.getElementById('v-conf-etape-txt').textContent =
            confE.toFixed(1) + '%';
        document.getElementById('v-conf-etape-bar').style.width =
            Math.min(confE, 100) + '%';

        document.getElementById('v-outil').textContent = outil
            ? outil.replace('tool_', '').replace(/_/g, ' ')
            : 'Aucun outil détecté';
        document.getElementById('v-outil').className =
            'result-value ' + (outil ? 'success' : 'muted');
        document.getElementById('v-conf-outil-txt').textContent =
            confO > 0 ? confO.toFixed(1) + '%' : '—';
        document.getElementById('v-conf-outil-bar').style.width =
            Math.min(confO, 100) + '%';

        if (outils.length > 0) {
            document.getElementById('all-tools-container')
                .style.display = 'block';
            document.getElementById('all-tools-list').innerHTML =
                outils.sort((a, b) => b.confiance - a.confiance)
                      .map(o =>
                          '<span class="tool-pill tool-pill-detected">'
                          + o.classe + ' '
                          + parseFloat(o.confiance).toFixed(0)
                          + '%</span>').join('');
        } else {
            document.getElementById('all-tools-container')
                .style.display = 'none';
        }

        if (etape && confE > 50) {
            const etapeNum = etape.match(/\d+/)?.[0] || '?';
            const nomEtape = etape.replace('ETAPE_', 'Etape ')
                                  .replace(/_/g, ' ');

            addMsgYolo(nomEtape, confE);

            const msgAgent = `je suis à l'étape ${etapeNum}`;
            const r2 = await fetch(API + '/interagir', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    session_id:        sessionId,
                    input_utilisateur: msgAgent
                })
            });
            const d2 = await r2.json();

            if (d2.reponse) {
                addMsg('npc',
                    d2.reponse.message ||
                    d2.reponse.message_npc || '...');
                updateMetrics(d2.reponse);

                if (d2.reponse.message_type === 'fin') {
                    afficherScoreFinal(d2.reponse);
                }
                if (d2.image_outil) {
                    afficherImageOutil(
                        d2.image_outil,
                        d2.reponse.outil_donne);
                }
            }

        } else if (!etape) {
            addMsg('npc',
                'YOLOv8 n\'a pas pu identifier ' +
                'l\'étape chirurgicale. ' +
                'Essaie une autre image.');
        }

    } catch(e) {
        document.getElementById('v-etape').textContent = 'Erreur API';
        document.getElementById('v-outil').textContent = 'Erreur API';
        addMsg('npc', 'Erreur lors de l\'analyse visuelle.');
    }

    btn.innerHTML = '&#129504; Analyser avec YOLOv8';
    btn.disabled = false;
}

// ── METRICS ───────────────────────────────────────────────
function updateMetrics(r) {
    if (!r) return;
    const order  = r.etape_order || '—';
    const nom    = (r.etape_nom || '').replace('ETAPE_', '')
                                      .replace(/_/g, ' ');
    const prog   = parseFloat(r.progression || 0);
    const errors = r.nombre_erreurs || 0;
    const comp   = (r.etapes_completees || []).length;

    document.getElementById('m-etape').textContent = 'Etape ' + order;
    document.getElementById('m-etape-nom').textContent = nom;
    document.getElementById('m-prog').textContent = prog.toFixed(1) + '%';
    document.getElementById('prog-fill').style.width =
        Math.min(prog, 100) + '%';
    document.getElementById('m-errors').textContent = errors;
    document.getElementById('m-comp').textContent = comp;

    const outils   = r.outils_requis || [];
    const outilsEl = document.getElementById('outils-requis');
    outilsEl.innerHTML = outils.length > 0
        ? outils.map(o =>
            '<span class="tool-pill tool-pill-required">'
            + o.replace('tool_', '').replace(/_/g, ' ')
            + '</span>').join('')
        : '<span style="font-size:12px;color:#999;">—</span>';

    const compList = r.etapes_completees || [];
    document.getElementById('etapes-comp').textContent =
        compList.length > 0
            ? compList.length + ' étape(s) complétée(s)'
            : 'Aucune';
}

// ── MICROPHONE — Toggle Web Speech / Whisper ──────────────
function toggleWhisperMode() {
    forceWhisper = !forceWhisper;
    const btn = document.getElementById('whisper-toggle-btn');
    if (btn) {
        btn.textContent = forceWhisper
            ? '🎯 Whisper ON'
            : '⚡ Web Speech ON';
        btn.style.background = forceWhisper ? '#fef3e0' : 'white';
        btn.style.borderColor = forceWhisper ? '#F39C12' : '#ccc';
    }
}

function toggleMic() {
    const btn    = document.getElementById('mic-btn');
    const status = document.getElementById('mic-status');

    if (!isRecording) {

        if (!forceWhisper &&
            ('webkitSpeechRecognition' in window ||
             'SpeechRecognition' in window)) {

            // ── Web Speech API ────────────────────────────
            const SR = window.SpeechRecognition ||
                       window.webkitSpeechRecognition;

            recognition = new SR();
            recognition.lang           = 'fr-FR';
            recognition.continuous     = false;
            recognition.interimResults = true;

            recognition.onstart = () => {
                isRecording = true;
                btn.className = 'btn-mic recording';
                status.className = 'mic-status active';
                status.textContent = '⚡ Parlez...';
            };

            recognition.onresult = (event) => {
                const result = event.results[event.results.length - 1];
                const transcript = result[0].transcript;
                const isFinal    = result.isFinal;

                document.getElementById('msg-input').value = transcript;

                if (isFinal) {
                    status.className = 'mic-status';
                    status.textContent = `⚡ Web Speech : "${transcript}"`;
                    envoyerTexteAgent(transcript);
                }
            };

            recognition.onerror = (e) => {
                console.log('Web Speech erreur:', e.error);
                status.className = 'mic-status whisper';
                status.textContent = 'Web Speech indispo → Whisper';
                enregistrerWhisper();
            };

            recognition.onend = () => {
                isRecording = false;
                btn.className = 'btn-mic';
            };

            recognition.start();

        } else {
            // ── Whisper forcé ou Web Speech indisponible ──
            enregistrerWhisper();
        }

    } else {
        if (recognition) recognition.stop();
        stopMic();
    }
}

// ── Envoyer texte transcrit à l'agent ──────────────────────
async function envoyerTexteAgent(texte) {
    addMsg('user', '🎤 ' + texte);
    document.getElementById('msg-input').value = '';

    try {
        const r = await fetch(API + '/interagir', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                session_id:        sessionId,
                input_utilisateur: texte
            })
        });
        const d = await r.json();

        if (d.reponse) {
            addMsg('npc',
                d.reponse.message ||
                d.reponse.message_npc || '...');
            updateMetrics(d.reponse);

            if (d.reponse.message_type === 'fin') {
                afficherScoreFinal(d.reponse);
            }
            if (d.image_outil) {
                afficherImageOutil(d.image_outil, d.reponse.outil_donne);
            } else {
                cacherImageOutil();
            }
        }
    } catch(e) {
        addMsg('npc', 'Erreur de connexion à l\'API.');
    }
}

// ── Whisper ────────────────────────────────────────────────
function enregistrerWhisper() {
    const btn    = document.getElementById('mic-btn');
    const status = document.getElementById('mic-status');

    navigator.mediaDevices.getUserMedia({ audio: true })
        .then(stream => {
            const mediaRecorder = new MediaRecorder(stream);
            const audioChunks   = [];

            mediaRecorder.ondataavailable = (e) => {
                audioChunks.push(e.data);
            };

            mediaRecorder.onstop = async () => {
                status.textContent = '🎯 Whisper transcrit...';

                const audioBlob   = new Blob(audioChunks,
                    { type: 'audio/webm' });
                const arrayBuffer = await audioBlob.arrayBuffer();
                const base64Audio = btoa(
                    String.fromCharCode(
                        ...new Uint8Array(arrayBuffer)));

                try {
                    const r = await fetch(API + '/interagir_voix', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            session_id:   sessionId,
                            audio_base64: base64Audio
                        })
                    });
                    const d = await r.json();

                    document.getElementById('msg-input').value =
                        d.transcription;
                    addMsg('user', '🎤 ' + d.transcription);
                    addMsg('npc',
                        d.reponse.message ||
                        d.reponse.message_npc || '...');
                    updateMetrics(d.reponse);

                    if (d.reponse &&
                        d.reponse.message_type === 'fin') {
                        afficherScoreFinal(d.reponse);
                    }
                    if (d.image_outil) {
                        afficherImageOutil(
                            d.image_outil,
                            d.reponse.outil_donne);
                    } else {
                        cacherImageOutil();
                    }

                    status.className = 'mic-status';
                    status.textContent =
                        '🎯 Whisper : "' + d.transcription + '"';

                } catch(e) {
                    status.className = 'mic-status whisper';
                    status.textContent = 'Erreur Whisper';
                }

                stream.getTracks().forEach(t => t.stop());
            };

            mediaRecorder.start();
            window._mediaRecorder = mediaRecorder;
            isRecording = true;
            btn.className = 'btn-mic recording';
            status.className = 'mic-status active';
            status.textContent =
                '🎯 Enregistrement Whisper... Cliquez stop';
        })
        .catch(() => {
            status.className = 'mic-status whisper';
            status.textContent = 'Microphone non accessible';
        });
}

function stopMic() {
    isRecording = false;
    document.getElementById('mic-btn').className = 'btn-mic';
    if (window._mediaRecorder &&
        window._mediaRecorder.state === 'recording') {
        window._mediaRecorder.stop();
    }
    const status = document.getElementById('mic-status');
    status.className = 'mic-status';
    status.textContent = 'Microphone arrêté';
}

async function forcerScoreFinal() {
    try {
        const r = await fetch(API + '/score_demo', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({session_id: sessionId})
        });
        const d = await r.json();
        if (d.score) {
            afficherScoreFinal(d.score);
        }
    } catch(e) {
        addMsg('npc', 'Erreur score démo.');
    }
}

// ── INIT ──────────────────────────────────────────────────
window.onload = function() {
    window.speechSynthesis.getVoices();
    setTimeout(() => window.speechSynthesis.getVoices(), 500);
    checkAPI();
};