$(function () {

  // API endpoint — set via config.js at deploy time
  const API_ENDPOINT = (typeof window.API_ENDPOINT !== 'undefined' && window.API_ENDPOINT)
    ? window.API_ENDPOINT
    : '';

  const $chatWindow = $('#chatWindow');
  const $form       = $('#chatForm');
  const $input      = $('#messageInput');
  const $sendBtn    = $('#sendBtn');

  // ── Auto-resize textarea ──────────────────────────────────────────────────
  $input.on('input', function () {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
  });

  // Submit on Enter (Shift+Enter = newline)
  $input.on('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      $form.trigger('submit');
    }
  });

  // ── DOM helpers ────────────────────────────────────────────────────────────
  function escapeHtml(str) {
    return $('<div>').text(str).html();
  }

  // Convert plain text into <p> tags (double newline = paragraph break)
  function textToBubbleHtml(text) {
    return text.trim()
      .split(/\n{2,}/)
      .map(para => `<p>${escapeHtml(para).replace(/\n/g, '<br>')}</p>`)
      .join('');
  }

  function buildMessage(role, htmlContent) {
    const avatarLabel = role === 'bot' ? 'AI' : 'You';
    return $(`
      <div class="message ${role}">
        <div class="avatar ${role}-avatar" aria-hidden="true">${avatarLabel}</div>
        <div class="bubble">${htmlContent}</div>
      </div>
    `);
  }

  function buildTypingIndicator() {
    return $(`
      <div class="message bot" id="typingMsg">
        <div class="avatar bot-avatar" aria-hidden="true">AI</div>
        <div class="bubble typing-indicator">
          <span></span><span></span><span></span>
        </div>
      </div>
    `);
  }

  function scrollToBottom() {
    $chatWindow.scrollTop($chatWindow[0].scrollHeight);
  }

  function setLoading(isLoading) {
    $sendBtn.prop('disabled', isLoading);
    $input.prop('disabled', isLoading);
  }

  // ── API call ──────────────────────────────────────────────────────────────
  function sendMessage(message) {
    if (!API_ENDPOINT) {
      return $.Deferred().reject(
        new Error('API endpoint is not configured. Please set the API_ENDPOINT in config.js.')
      ).promise();
    }

    return $.ajax({
      url: API_ENDPOINT,
      method: 'POST',
      contentType: 'application/json',
      dataType: 'json',
      data: JSON.stringify({ message }),
    }).then(function (data) {
      // Handle both response shapes from Lambda
      if (typeof data.response === 'string') return data.response;
      if (typeof data.body === 'string') {
        try {
          const parsed = JSON.parse(data.body);
          return parsed.response || data.body;
        } catch (_) {
          return data.body;
        }
      }
      return JSON.stringify(data);
    });
  }

  // ── Form submit ───────────────────────────────────────────────────────────
  $form.on('submit', function (e) {
    e.preventDefault();

    const text = $input.val().trim();
    if (!text) return;

    // Reset input
    $input.val('').css('height', 'auto');
    setLoading(true);

    // Append user message
    $chatWindow.append(buildMessage('user', textToBubbleHtml(text)));

    // Show typing indicator
    const $typing = buildTypingIndicator();
    $chatWindow.append($typing);
    scrollToBottom();

    sendMessage(text)
      .done(function (reply) {
        $typing.remove();
        $chatWindow.append(buildMessage('bot', textToBubbleHtml(reply)));
      })
      .fail(function (err) {
        $typing.remove();
        const errText = err.message || 'Sorry, something went wrong. Please try again.';
        $chatWindow.append(buildMessage('error', `<p>${escapeHtml(errText)}</p>`));
        console.error('Chat API error:', err);
      })
      .always(function () {
        setLoading(false);
        $input.trigger('focus');
        scrollToBottom();
      });
  });

  // Focus input on load
  $input.trigger('focus');

});
