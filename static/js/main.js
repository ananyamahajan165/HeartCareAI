// ==================== MULTI-STEP FORM ====================
function initMultiStepForm(formId, totalSteps) {
  const form = document.getElementById(formId);
  if (!form) return;
  let current = 1;

  const steps = form.querySelectorAll('.form-step');
  const indicators = document.querySelectorAll('.step-indicator .step');
  const nextBtn = document.getElementById('nextBtn');
  const prevBtn = document.getElementById('prevBtn');
  const submitBtn = document.getElementById('submitBtn');

  function render() {
    steps.forEach(s => s.classList.toggle('active', parseInt(s.dataset.step) === current));
    indicators.forEach(i => i.classList.toggle('active', parseInt(i.dataset.step) <= current));
    prevBtn.style.display = current === 1 ? 'none' : 'inline-block';
    nextBtn.style.display = current === totalSteps ? 'none' : 'inline-block';
    submitBtn.style.display = current === totalSteps ? 'inline-block' : 'none';
  }

  nextBtn.addEventListener('click', () => {
    const activeStep = form.querySelector(`.form-step[data-step="${current}"]`);
    const inputs = activeStep.querySelectorAll('input[required], select[required]');
    for (const inp of inputs) {
      if (!inp.value) { inp.reportValidity(); return; }
    }
    if (current < totalSteps) { current++; render(); }
  });

  prevBtn.addEventListener('click', () => {
    if (current > 1) { current--; render(); }
    else { window.history.back(); }
  });

  render();
}

// ==================== BP ADAPTIVE TOGGLE ====================
function initBPToggle() {
  const yesBtn = document.querySelector('[data-target="bp-yes"]');
  const noBtn = document.querySelector('[data-target="bp-no"]');
  const bpFields = document.getElementById('bp-fields');
  const hasBpInput = document.getElementById('f_has_bp');
  if (!yesBtn) return;

  yesBtn.addEventListener('click', () => {
    yesBtn.classList.add('active'); noBtn.classList.remove('active');
    bpFields.style.display = 'grid';
    hasBpInput.value = 'yes';
    document.getElementById('f_ap_hi').required = true;
    document.getElementById('f_ap_lo').required = true;
  });
  noBtn.addEventListener('click', () => {
    noBtn.classList.add('active'); yesBtn.classList.remove('active');
    bpFields.style.display = 'none';
    hasBpInput.value = 'no';
    document.getElementById('f_ap_hi').required = false;
    document.getElementById('f_ap_lo').required = false;
  });
}

// ==================== VOICE ASSESSMENT ====================
function initVoiceAssessment(fieldMap) {
  const micBtn = document.getElementById('micBtn');
  const sampleBtn = document.getElementById('sampleVoiceBtn');
  const confirmBox = document.getElementById('voiceConfirmBox');
  const confirmFields = document.getElementById('voiceConfirmFields');
  if (!micBtn) return;

  const SAMPLE_TEXT = "I am 48 years old, 175 cm tall, weigh 82 kg, I don't smoke and BP is 130 over 85";

  function processTranscript(transcript) {
    fetch('/api/parse-voice', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({transcript})
    })
    .then(r => r.json())
    .then(data => {
      showConfirmation(data.extracted);
    });
  }

  function showConfirmation(extracted) {
    confirmFields.innerHTML = '';
    const labels = {age: 'Age', height: 'Height (cm)', weight: 'Weight (kg)',
                    ap_hi: 'Systolic BP', ap_lo: 'Diastolic BP', sex: 'Sex', smoking: 'Smoking'};
    for (const [key, val] of Object.entries(extracted)) {
      if (key === 'has_bp') continue;
      const div = document.createElement('div');
      div.style.cssText = 'display:flex; justify-content:space-between; padding:4px 0;';
      div.innerHTML = `<span>${labels[key] || key}</span><strong>${val}</strong>`;
      confirmFields.appendChild(div);
    }
    const applyBtn = document.createElement('button');
    applyBtn.type = 'button';
    applyBtn.className = 'btn btn-primary';
    applyBtn.style.marginTop = '10px';
    applyBtn.textContent = 'Apply to Form (review before submitting)';
    applyBtn.onclick = () => applyToForm(extracted);
    confirmFields.appendChild(applyBtn);
    confirmBox.style.display = 'block';
  }

  function applyToForm(extracted) {
    for (const [key, val] of Object.entries(extracted)) {
      const fieldId = fieldMap[key];
      if (fieldId && document.getElementById(fieldId)) {
        document.getElementById(fieldId).value = val;
      }
      if (key === 'has_bp' && val === 'yes') {
        document.querySelector('[data-target="bp-yes"]')?.click();
      }
    }
  }

  sampleBtn?.addEventListener('click', () => processTranscript(SAMPLE_TEXT));

  micBtn.addEventListener('click', () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('Speech recognition is not supported in this browser. Try Chrome, or use "Load Sample Voice Prompt".');
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.onstart = () => micBtn.classList.add('listening');
    recognition.onend = () => micBtn.classList.remove('listening');
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      processTranscript(transcript);
    };
    recognition.start();
  });
}

// ==================== TRAJECTORY CHART ====================
function renderTrajectoryChart(canvasId, data) {
  const ctx = document.getElementById(canvasId);
  new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        {
          label: 'Calibrated Risk Score (%)',
          data: data.scores,
          borderColor: '#e11d48',
          backgroundColor: 'rgba(225,29,72,0.08)',
          fill: true,
          tension: 0.3,
          yAxisID: 'y',
          pointRadius: 5,
        },
        {
          label: 'Systolic BP (mmHg)',
          data: data.systolic,
          borderColor: '#2563eb',
          borderDash: [5, 5],
          fill: false,
          tension: 0.3,
          yAxisID: 'y1',
          pointRadius: 4,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { min: 0, max: 100, position: 'left', title: {display: true, text: 'Cardiovascular Risk Score (%)'} },
        y1: { min: 60, max: 200, position: 'right', grid: {drawOnChartArea: false}, title: {display: true, text: 'Systolic BP (mmHg)'} }
      }
    }
  });
}

// ==================== WHAT-IF SIMULATOR ====================
function initSimulator(baselineScore, baselineCategory) {
  const weightSlider = document.getElementById('weightSlider');
  const bpSlider = document.getElementById('bpSlider');
  const sleepSlider = document.getElementById('sleepSlider');
  const smokeNo = document.getElementById('smokeNo');
  const smokeYes = document.getElementById('smokeYes');
  const activeYes = document.getElementById('activeYes');
  const activeNo = document.getElementById('activeNo');

  let state = {
    weight: parseFloat(weightSlider.value),
    ap_hi: parseFloat(bpSlider.value),
    sleep_hours: parseFloat(sleepSlider.value),
    smoke: 0,
    active: 1,
  };

  let debounceTimer;
  function runSimulation() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      fetch('/api/simulate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(state)
      })
      .then(r => r.json())
      .then(data => {
        if (data.error) return;
        document.getElementById('simScore').textContent = data.simulated_score + '%';
        const badge = document.getElementById('simBadge');
        badge.textContent = data.category;
        badge.className = 'risk-badge ' + data.category;
        const deltaTag = document.getElementById('deltaTag');
        const sign = data.delta > 0 ? '+' : '';
        deltaTag.textContent = `${sign}${data.delta}% DELTA VS BASELINE`;
      });
    }, 350);
  }

  weightSlider.addEventListener('input', () => {
    document.getElementById('weightVal').textContent = weightSlider.value + ' KG';
    state.weight = parseFloat(weightSlider.value);
    runSimulation();
  });
  bpSlider.addEventListener('input', () => {
    document.getElementById('bpVal').textContent = bpSlider.value + ' MMHG';
    state.ap_hi = parseFloat(bpSlider.value);
    runSimulation();
  });
  sleepSlider.addEventListener('input', () => {
    document.getElementById('sleepVal').textContent = parseFloat(sleepSlider.value).toFixed(1) + ' HRS';
    state.sleep_hours = parseFloat(sleepSlider.value);
    runSimulation();
  });
  smokeNo.addEventListener('click', () => {
    smokeNo.classList.add('active'); smokeYes.classList.remove('active');
    state.smoke = 0; runSimulation();
  });
  smokeYes.addEventListener('click', () => {
    smokeYes.classList.add('active'); smokeNo.classList.remove('active');
    state.smoke = 1; runSimulation();
  });
  activeYes.addEventListener('click', () => {
    activeYes.classList.add('active'); activeNo.classList.remove('active');
    state.active = 1; runSimulation();
  });
  activeNo.addEventListener('click', () => {
    activeNo.classList.add('active'); activeYes.classList.remove('active');
    state.active = 0; runSimulation();
  });
}
