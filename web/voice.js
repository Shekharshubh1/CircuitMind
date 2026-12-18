// Voice stays opt-in. The browser decides whether transcription uses its own service.
import { $, message } from './ui.js';

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (Recognition) {
  const button = $('dictate');
  button.hidden = false;
  button.onclick = () => {
    if (!window.confirm('Your browser may send audio to its speech service. Start dictation?')) return;
    const speech = new Recognition();
    speech.lang = 'en-IN';
    speech.interimResults = false;
    speech.onstart = () => {
      button.disabled = true;
      message('hint', 'Listening…');
    };
    speech.onresult = event => {
      $('brief').value = event.results[0][0].transcript.slice(0, 1600);
      message('hint', 'Check the transcript, especially numbers and units, then fill the fields.');
    };
    speech.onerror = () => message('hint', 'Dictation was unavailable. Type a brief instead.');
    speech.onend = () => {
      button.disabled = false;
      if ($('hint').textContent === 'Listening…') message('hint', 'No transcript received.');
    };
    try { speech.start(); }
    catch { message('hint', 'The browser could not start dictation.'); }
  };
}
