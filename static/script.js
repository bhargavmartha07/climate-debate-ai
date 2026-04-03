document.addEventListener('DOMContentLoaded', () => {
    const startBtn = document.getElementById('startBtn');
    const topicInput = document.getElementById('topic');
    const roundsSelect = document.getElementById('rounds');
    const transcriptDiv = document.getElementById('transcript');
    const loadingDiv = document.getElementById('loading');

    startBtn.addEventListener('click', async () => {
        const topic = topicInput.value.trim();
        const rounds = parseInt(roundsSelect.value);

        if (!topic) {
            alert('Please enter a debate topic.');
            return;
        }

        // Reset UI
        transcriptDiv.innerHTML = '';
        loadingDiv.style.display = 'block';
        startBtn.disabled = true;

        try {
            const response = await fetch('/debate/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ topic, rounds }),
            });

            if (!response.ok) {
                throw new Error('Failed to fetch debate results.');
            }

            const data = await response.json();
            renderTranscript(data.messages);
        } catch (error) {
            console.error('Debate Error:', error);
            alert('An error occurred during the debate simulation. Please ensure Ollama is running.');
        } finally {
            loadingDiv.style.display = 'none';
            startBtn.disabled = false;
        }
    });

    function renderTranscript(messages) {
        messages.forEach((msg, index) => {
            setTimeout(() => {
                const msgEl = document.createElement('div');
                msgEl.className = 'message';
                
                const date = new Date(msg.timestamp);
                const timeStr = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });

                msgEl.innerHTML = `
                    <div class="message-header">
                        <div>
                            <span class="agent-badge ${msg.agent}-badge">${msg.agent}</span>
                            <span class="stance-badge">Stance: ${msg.stance}</span>
                        </div>
                        <div class="round-indicator">Round ${msg.round} • ${timeStr}</div>
                    </div>
                    <div class="content">
                        ${msg.message}
                    </div>
                `;
                transcriptDiv.appendChild(msgEl);
                msgEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }, index * 500); // Staggered appearance
        });
    }
});