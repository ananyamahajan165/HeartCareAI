(() => {
  const charts = new Map();
  const palette = ['#39d5e8', '#5394ff', '#bd8cff', '#ffb454', '#6ce0ad', '#ff7b96'];

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    })[character]);
  }

  function setOutput(id, content, className = '') {
    const element = document.getElementById(id);
    if (!element) return;
    element.className = `lab-output ${className}`.trim();
    element.innerHTML = content;
  }

  function showError(id, message) {
    setOutput(id, `<div class="lab-error">${escapeHtml(message)}</div>`);
  }

  async function post(url, payload) {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Request failed (${response.status}).`);
    return result;
  }

  async function run(button, outputIds, url, payload, render) {
    button.disabled = true;
    button.classList.add('is-loading');
    outputIds.forEach((id) => {
      setOutput(id, '<div class="lab-loading"><span class="loader-dot"></span> Training and calculating results…</div>');
    });
    try {
      const result = await post(url, payload);
      render(result);
    } catch (error) {
      outputIds.forEach((id) => showError(id, error.message || 'The lab could not finish. Please check the inputs and try again.'));
    } finally {
      button.disabled = false;
      button.classList.remove('is-loading');
    }
  }

  function chart(id, config) {
    const canvas = document.getElementById(id);
    if (!canvas || typeof Chart === 'undefined') return;
    if (charts.has(id)) charts.get(id).destroy();
    const instance = new Chart(canvas, config);
    charts.set(id, instance);
  }

  function selectedValues(id) {
    const select = document.getElementById(id);
    return Array.from(select.selectedOptions, (option) => option.value);
  }

  function metricCards(items) {
    return `<div class="lab-metric-grid">${items.map(([label, value]) => `
      <div class="lab-metric"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>
    `).join('')}</div>`;
  }

  function renderRegression(result) {
    setOutput('regressionOutput', `
      <div class="lab-result-heading">${escapeHtml(result.dataset)} · ${result.actual_predicted.length} held-out observations plotted</div>
      <div class="table-scroll"><table class="lab-table"><thead><tr><th>Algorithm</th><th>MAE</th><th>MSE</th><th>RMSE</th><th>R²</th></tr></thead>
      <tbody>${result.models.map((model) => `<tr><td>${escapeHtml(model.model)}</td><td>${model.mae}</td><td>${model.mse}</td><td>${model.rmse}</td><td>${model.r2}</td></tr>`).join('')}</tbody></table></div>
      <p class="lab-footnote">${escapeHtml(result.explanation['Simple Linear Regression'])} ${escapeHtml(result.explanation['Multiple Linear Regression'])} ${escapeHtml(result.explanation['Polynomial Regression'])}</p>
    `);
    const values = result.actual_predicted;
    const extent = Math.max(...values.map((point) => Math.max(point.actual, point.predicted)));
    const minimum = Math.min(...values.map((point) => Math.min(point.actual, point.predicted)));
    chart('regressionChart', {
      type: 'scatter',
      data: {
        datasets: [
          { label: 'Held-out prediction', data: values.map((point) => ({ x: point.actual, y: point.predicted })), backgroundColor: palette[0] },
          { label: 'Ideal prediction', data: [{ x: minimum, y: minimum }, { x: extent, y: extent }], showLine: true, pointRadius: 0, borderColor: '#93a8c4', borderDash: [5, 5] }
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { title: { display: true, text: 'Actual vs predicted values' } },
        scales: { x: { title: { display: true, text: 'Actual' } }, y: { title: { display: true, text: 'Predicted' } } }
      }
    });
  }

  function renderClassification(result) {
    const metrics = result.metrics;
    const comparisonRows = result.comparisons;
    const table = `<div class="table-scroll"><table class="lab-table"><thead><tr>
      <th>Algorithm</th><th>Train acc.</th><th>Test acc.</th><th>CV mean ± SD</th><th>Precision</th><th>Recall</th><th>F1</th>
      </tr></thead><tbody>${comparisonRows.map((row) => `<tr class="${row.model === result.selected_model ? 'selected-row' : ''}">
        <td>${escapeHtml(row.model)}</td><td>${row.train_accuracy}</td><td>${row.accuracy}</td>
        <td>${row.cv_accuracy} ± ${row.cv_std}</td><td>${row.precision}</td><td>${row.recall}</td><td>${row.f1}</td>
      </tr>`).join('')}</tbody></table></div>`;
    setOutput('comparisonOutput', `
      <div class="lab-result-heading">${escapeHtml(result.dataset)} · ${result.sample_count.toLocaleString()} cleaned rows</div>
      ${table}
    `);
    setOutput('classificationOutput', `
      <div class="lab-result-heading">${escapeHtml(result.selected_model)} · ${escapeHtml(result.dataset)}</div>
      ${metricCards([
        ['Accuracy', metrics.accuracy], ['Precision', metrics.precision], ['Recall', metrics.recall],
        ['F1 score', metrics.f1], ['Train accuracy', result.train_accuracy], ['Test accuracy', result.test_accuracy]
      ])}
      <div class="lab-subheading">Cross-validation (stratified 3-fold)</div>
      <div class="cv-list">${result.cross_validation.map((item) => `<span>${escapeHtml(item.model)} <b>${item.mean_accuracy} ± ${item.std}</b></span>`).join('')}</div>
    `);
    const matrix = result.confusion_matrix;
    const maxCell = Math.max(1, ...matrix.flat());
    const cell = (value, label) => `<div class="heat-cell" style="--cell-strength:${(0.12 + value / maxCell * 0.58).toFixed(2)}" title="${escapeHtml(label)}: ${value}">
      <small>${escapeHtml(label)}</small><strong>${value}</strong></div>`;
    document.getElementById('confusionHeatmap').innerHTML = `
      <h3 class="chart-title">Confusion matrix · actual rows × predicted columns</h3>
      <div class="confusion-grid" role="img" aria-label="True negative ${matrix[0][0]}, false positive ${matrix[0][1]}, false negative ${matrix[1][0]}, true positive ${matrix[1][1]}">
        <div></div><b>Predicted 0</b><b>Predicted 1</b>
        <b>Actual 0</b>${cell(matrix[0][0], 'True negative')}${cell(matrix[0][1], 'False positive')}
        <b>Actual 1</b>${cell(matrix[1][0], 'False negative')}${cell(matrix[1][1], 'True positive')}
      </div>`;
    chart('modelComparisonChart', {
      type: 'bar',
      data: {
        labels: comparisonRows.map((row) => row.model),
        datasets: [
          { label: 'Test accuracy', data: comparisonRows.map((row) => row.accuracy), backgroundColor: palette[0] },
          { label: '3-fold CV accuracy', data: comparisonRows.map((row) => row.cv_accuracy), backgroundColor: palette[1] }
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { title: { display: true, text: 'Six classifier comparison' } },
        scales: { y: { min: 0, max: 1, title: { display: true, text: 'Accuracy' } } }
      }
    });
    const importance = result.feature_importance;
    if (importance.length) {
      document.getElementById('featureChartNote').textContent = '';
      chart('featureChart', {
        type: 'bar',
        data: { labels: importance.map((item) => item.feature), datasets: [{ label: 'Model feature importance', data: importance.map((item) => item.importance), backgroundColor: palette[1] }] },
        options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { title: { display: true, text: 'Model-specific feature importance' }, legend: { display: false } } }
      });
    } else {
      document.getElementById('featureChartNote').textContent = 'Feature importance is not directly available for this model.';
    }
    setOutput('predictionTable', `
      <h3 class="chart-title">Sample held-out predictions · probability of dataset label 1</h3>
      <div class="table-scroll"><table class="lab-table"><thead><tr><th>Row</th><th>Actual</th><th>Predicted</th><th>Probability</th></tr></thead>
      <tbody>${result.predictions.slice(0, 20).map((row, index) => `<tr><td>${index + 1}</td><td>${row.actual}</td><td>${row.predicted}</td><td>${(row.probability * 100).toFixed(1)}%</td></tr>`).join('')}</tbody></table></div>
    `);
  }

  function renderElbow(result) {
    chart('elbowChart', {
      type: 'line',
      data: { labels: result.elbow.map((row) => row.k), datasets: [
        { label: 'Inertia (elbow method)', data: result.elbow.map((row) => row.inertia), borderColor: palette[3], backgroundColor: palette[3], yAxisID: 'y' },
        { label: 'Silhouette score', data: result.elbow.map((row) => row.silhouette), borderColor: palette[0], backgroundColor: palette[0], yAxisID: 'y1' }
      ] },
      options: { responsive: true, maintainAspectRatio: false,
        plugins: { title: { display: true, text: `Choosing K · best silhouette at K = ${result.best_k_by_silhouette}` } },
        scales: { x: { title: { display: true, text: 'Number of clusters (K)' } },
          y: { position: 'left', title: { display: true, text: 'Inertia' } },
          y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'Silhouette' } } } }
    });
  }

  function renderClustering(result) {
    renderElbow(result);
    const score = result.silhouette_score === null ? 'Not defined (fewer than two usable clusters)' : result.silhouette_score;
    setOutput('clusteringOutput', `
      <div class="lab-result-heading">${escapeHtml(result.dataset)} · ${escapeHtml(result.algorithm)} · features: ${result.features.map(escapeHtml).join(', ')}</div>
      ${metricCards([['Silhouette score', score], ...result.cluster_sizes.map((item) => [`Cluster ${item.cluster}${item.cluster === -1 ? ' · noise' : ''}`, item.size])])}
      <p class="lab-footnote">${escapeHtml(result.explanation)} Point coordinates are the first two principal components; cluster fitting uses the selected standardized features.</p>
    `);
    const clusters = Array.from(new Set(result.points.map((point) => point.cluster))).sort((a, b) => a - b);
    chart('clusterChart', {
      type: 'scatter',
      data: { datasets: clusters.map((cluster, index) => ({
        label: cluster === -1 ? 'Noise' : `Cluster ${cluster}`,
        data: result.points.filter((point) => point.cluster === cluster).map((point) => ({ x: point.x, y: point.y })),
        backgroundColor: cluster === -1 ? '#8190a8' : palette[index % palette.length]
      })) },
      options: { responsive: true, maintainAspectRatio: false, plugins: { title: { display: true, text: 'Wine samples · PCA display of cluster labels' } }, scales: { x: { title: { display: true, text: 'Component 1' } }, y: { title: { display: true, text: 'Component 2' } } } }
    });
  }

  function renderAssociation(result) {
    const rules = result.rules;
    setOutput('associationOutput', `
      <div class="lab-result-heading">${escapeHtml(result.dataset)} · ${result.transaction_count} transactions</div>
      ${metricCards([
        ['Apriori itemsets', result.algorithm_comparison['Apriori frequent itemsets']],
        ['FP-Growth itemsets', result.algorithm_comparison['FP-Growth frequent itemsets']],
        ['Itemset counts match', result.algorithm_comparison.itemset_counts_match ? 'Yes' : 'No'],
        ['Rules passing thresholds', rules.length]
      ])}
      <h3 class="chart-title">Frequent itemsets</h3>
      <div class="itemset-list">${result.frequent_itemsets.map((itemset) => `<span>{ ${itemset.items.map(escapeHtml).join(', ')} } · support ${itemset.support}</span>`).join('') || '<span>No itemsets at these thresholds.</span>'}</div>
      <h3 class="chart-title">Association rules</h3>
      <div class="table-scroll"><table class="lab-table"><thead><tr><th>Antecedent</th><th>Consequent</th><th>Support</th><th>Confidence</th><th>Lift</th></tr></thead>
      <tbody>${rules.map((rule) => `<tr><td>{ ${rule.antecedent.map(escapeHtml).join(', ')} }</td><td>{ ${rule.consequent.map(escapeHtml).join(', ')} }</td><td>${rule.support}</td><td>${rule.confidence}</td><td>${rule.lift}</td></tr>`).join('') || '<tr><td colspan="5">No rules pass the current thresholds.</td></tr>'}</tbody></table></div>
    `);
    setOutput('recommendationOutput', `
      <div class="lab-result-heading">Recommendations based on “${escapeHtml(result.recommend_for)}”</div>
      <div class="recommendation-list">${result.recommendations.map((item) => `<article><span>Often paired with</span><strong>${escapeHtml(item.item)}</strong><small>Confidence ${item.confidence} · Lift ${item.lift}</small></article>`).join('') || '<p>No matching rules at these thresholds. Try lowering support or confidence.</p>'}</div>
      <p class="lab-footnote">Demonstration only: recommendations reflect co-occurrence in the small illustrative basket data, not causation or healthcare guidance.</p>
    `);
  }

  function renderPca(result) {
    setOutput('pcaOutput', `
      <div class="lab-result-heading">${escapeHtml(result.dataset)} · retaining ${result.selected_components} component(s)</div>
      ${metricCards([['Cumulative variance retained', `${(result.selected_cumulative_variance * 100).toFixed(1)}%`], ['Original features', result.features.length], ['Projected display', 'PC1 vs PC2']])}
      <div class="table-scroll"><table class="lab-table"><thead><tr><th>Component</th><th>Explained variance</th><th>Cumulative variance</th></tr></thead>
      <tbody>${result.explained_variance.map((value, index) => `<tr><td>PC${index + 1}${index < result.selected_components ? ' · retained' : ''}</td><td>${(value * 100).toFixed(2)}%</td><td>${(result.cumulative_variance[index] * 100).toFixed(2)}%</td></tr>`).join('')}</tbody></table></div>
    `);
    const labels = result.explained_variance.map((_, index) => `PC${index + 1}`);
    chart('varianceChart', {
      type: 'line',
      data: { labels, datasets: [
        { label: 'Individual variance', data: result.explained_variance, borderColor: palette[0], backgroundColor: palette[0], yAxisID: 'y' },
        { label: 'Cumulative variance', data: result.cumulative_variance, borderColor: palette[1], backgroundColor: palette[1], yAxisID: 'y1' }
      ] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { title: { display: true, text: 'Explained and cumulative variance' } }, scales: { y: { min: 0, max: 1, title: { display: true, text: 'Individual ratio' } }, y1: { min: 0, max: 1, position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'Cumulative ratio' } } } }
    });
    const classes = Array.from(new Set(result.points.map((point) => point.class)));
    chart('pcaChart', {
      type: 'scatter',
      data: { datasets: classes.map((value, index) => ({
        label: `Wine class ${value + 1}`,
        data: result.points.filter((point) => point.class === value).map((point) => ({ x: point.x, y: point.y })),
        backgroundColor: palette[index % palette.length]
      })) },
      options: { responsive: true, maintainAspectRatio: false, plugins: { title: { display: true, text: 'Wine samples · first two principal components' } }, scales: { x: { title: { display: true, text: 'PC1' } }, y: { title: { display: true, text: 'PC2' } } } }
    });
  }

  function renderReinforcement(result) {
    setOutput('reinforcementOutput', `
      <div class="lab-result-heading">Training complete · ${result.parameters.episodes} episodes</div>
      ${metricCards([['Learned path steps', result.path.length - 1], ['Goal reached in last 100', `${(result.success_rate_last_100 * 100).toFixed(0)}%`], ['Start', `(${result.start.join(', ')})`], ['Goal', `(${result.goal.join(', ')})`]])}
    `);
    const path = new Set(result.path.map((position) => position.join(',')));
    const walls = new Set(result.walls.map((position) => position.join(',')));
    const grid = document.getElementById('gridWorld');
    grid.innerHTML = '';
    for (let row = 0; row < result.grid_size; row += 1) {
      for (let column = 0; column < result.grid_size; column += 1) {
        const key = `${row},${column}`;
        const cell = document.createElement('div');
        cell.className = 'grid-cell';
        cell.textContent = key === result.start.join(',') ? 'START' : key === result.goal.join(',') ? 'GOAL' : walls.has(key) ? 'WALL' : path.has(key) ? '→' : '';
        cell.classList.toggle('path-cell', path.has(key));
        cell.classList.toggle('wall-cell', walls.has(key));
        cell.title = key === result.start.join(',') ? 'Start state' : key === result.goal.join(',') ? 'Goal state' : walls.has(key) ? 'Blocked cell' : path.has(key) ? 'Learned path' : 'Open cell';
        grid.appendChild(cell);
      }
    }
    const rewards = result.episode_rewards;
    const windowSize = Math.max(1, Math.floor(rewards.length / 100));
    const means = [];
    for (let start = 0; start < rewards.length; start += windowSize) {
      const group = rewards.slice(start, start + windowSize);
      means.push(group.reduce((sum, value) => sum + value, 0) / group.length);
    }
    chart('rewardChart', {
      type: 'line',
      data: { labels: means.map((_, index) => `Episode ${Math.min((index + 1) * windowSize, rewards.length)}`), datasets: [{ label: `Mean reward per ${windowSize} episode(s)`, data: means, borderColor: palette[0], backgroundColor: 'rgba(57,213,232,.12)', fill: true, pointRadius: 0, tension: 0.2 }] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { title: { display: true, text: 'Q-learning reward during training' } }, scales: { x: { ticks: { maxTicksLimit: 8 } } } }
    });
  }

  function renderComplexity(result) {
    setOutput('complexityOutput', `
      <div class="lab-result-heading">${escapeHtml(result.dataset)} · Decision Tree depth experiment</div>
      <div class="table-scroll"><table class="lab-table"><thead><tr><th>Max depth</th><th>Training accuracy</th><th>Testing accuracy</th><th>Diagnosis</th></tr></thead>
      <tbody>${result.points.map((point) => `<tr><td>${escapeHtml(point.depth)}</td><td>${point.train_accuracy}</td><td>${point.test_accuracy}</td><td>${escapeHtml(point.diagnosis)}</td></tr>`).join('')}</tbody></table></div>
    `);
    chart('complexityChart', {
      type: 'line',
      data: { labels: result.points.map((point) => point.depth), datasets: [
        { label: 'Training accuracy', data: result.points.map((point) => point.train_accuracy), borderColor: palette[2], backgroundColor: palette[2] },
        { label: 'Testing accuracy', data: result.points.map((point) => point.test_accuracy), borderColor: palette[0], backgroundColor: palette[0] }
      ] },
      options: { responsive: true, maintainAspectRatio: false, plugins: { title: { display: true, text: 'Training vs test score as tree depth changes' } }, scales: { y: { min: 0, max: 1 } } }
    });
  }

  const actions = {
    'run-regression': (button) => run(button, ['regressionOutput'], '/api/aiml/regression', {
      features: selectedValues('regressionFeatures'), model: document.getElementById('regressionModel').value
    }, renderRegression),
    'run-classification': (button) => run(button, ['comparisonOutput', 'classificationOutput', 'predictionTable'], '/api/aiml/classification', {
      features: selectedValues('classificationFeatures'), model: document.getElementById('classificationModel').value
    }, renderClassification),
    'run-clustering': (button) => run(button, ['clusteringOutput'], '/api/aiml/clustering', {
      features: selectedValues('clusteringFeatures'),
      algorithm: document.getElementById('clusterAlgorithm').value,
      clusters: document.getElementById('clusterCount').value,
      eps: document.getElementById('clusterEps').value,
      min_samples: document.getElementById('clusterMinSamples').value
    }, renderClustering),
    'run-association': (button) => run(button, ['associationOutput', 'recommendationOutput'], '/api/aiml/association', {
      min_support: document.getElementById('minSupport').value,
      min_confidence: document.getElementById('minConfidence').value,
      recommend_for: document.getElementById('recommendItem').value
    }, renderAssociation),
    'run-recommendation': (button) => run(button, ['recommendationOutput'], '/api/aiml/association', {
      min_support: document.getElementById('minSupport').value,
      min_confidence: document.getElementById('minConfidence').value,
      recommend_for: document.getElementById('recommendItem').value
    }, renderAssociation),
    'run-pca': (button) => run(button, ['pcaOutput'], '/api/aiml/pca', {
      components: document.getElementById('pcaComponents').value
    }, renderPca),
    'run-reinforcement': (button) => run(button, ['reinforcementOutput'], '/api/aiml/reinforcement', {
      episodes: document.getElementById('rlEpisodes').value,
      learning_rate: document.getElementById('rlLearningRate').value,
      discount_factor: document.getElementById('rlDiscount').value,
      exploration_rate: document.getElementById('rlEpsilon').value
    }, renderReinforcement),
    'run-complexity': (button) => run(button, ['complexityOutput'], '/api/aiml/complexity', {}, renderComplexity)
  };

  document.querySelectorAll('[data-action]').forEach((button) => {
    button.addEventListener('click', () => actions[button.dataset.action]?.(button));
  });
  document.querySelectorAll('.lab-sidebar a').forEach((link) => {
    link.addEventListener('click', () => {
      document.querySelector('.lab-sidebar a.active')?.classList.remove('active');
      link.classList.add('active');
    });
  });
})();
