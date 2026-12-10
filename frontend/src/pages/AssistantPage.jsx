import { useRef, useState } from 'react';
import Layout from '../components/Layout';
import { confirmAction, rejectAction, sendChatMessage, uploadDocument } from '../services/api';

export default function AssistantPage({ onMenu }) {
  const [messages, setMessages] = useState([
    { role: 'model', content: 'Hello! I am your HireFlow AI recruitment assistant. How can I help with hiring workflows today?' },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const messagesEndRef = useRef(null);
  const documentInputRef = useRef(null);
  const [documentLoading, setDocumentLoading] = useState(false);
  const [actionLoadingId, setActionLoadingId] = useState(null);

  const scrollToEnd = () => {
    requestAnimationFrame(() => messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }));
  };

  const handleDocumentUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setDocumentLoading(true);
    setError('');
    try {
      const document = await uploadDocument(file);
      setMessages((current) => [
        ...current,
        { role: 'model', content: `Uploaded ${document.filename}. It is ready for document questions.`, sources: [`Document ${document.id}`], documentSources: [{ filename: document.filename, reference: 'Full document' }] },
      ]);
    } catch (requestError) {
      setError(requestError.message || 'Unable to upload document.');
    } finally {
      setDocumentLoading(false);
      event.target.value = '';
    }
  };

  const handleAction = async (actionId, approved) => {
    setActionLoadingId(actionId);
    setError('');
    try {
      const result = approved ? await confirmAction(actionId) : await rejectAction(actionId);
      setMessages((current) => [
        ...current,
        { role: 'model', content: approved ? `Action confirmed: ${JSON.stringify(result.result)}` : 'Action rejected. No database changes were made.' },
      ]);
    } catch (requestError) {
      setError(requestError.message || 'Unable to complete the action.');
    } finally {
      setActionLoadingId(null);
    }
  };

  const sendMessage = async (event) => {
    event.preventDefault();
    const message = input.trim();
    if (!message || loading) return;

    const nextMessages = [...messages, { role: 'user', content: message }];
    setMessages(nextMessages);
    setInput('');
    setError('');
    setLoading(true);
    scrollToEnd();

    try {
      const history = nextMessages
        .slice(0, -1)
        .map((item) => ({ role: item.role, content: item.content }));
      const result = await sendChatMessage(message, history);
      setMessages((current) => [
        ...current,
        {
          role: 'model',
          content: result.answer || result.response,
          sources: result.sources || [],
          data: result.data || null,
          documentSources: result.document_sources || [],
          pendingAction: result.pending_action || null,
        },
      ]);
    } catch (requestError) {
      setError(requestError.message || 'Unable to send your message.');
    } finally {
      setLoading(false);
      scrollToEnd();
    }
  };

  const clearChat = () => {
    setMessages([{ role: 'model', content: 'Chat cleared. How can I help with your recruitment workflow?' }]);
    setInput('');
    setError('');
  };

  return (
    <Layout title="AI Assistant" subtitle="Recruitment guidance powered by Gemini" onMenu={onMenu}>
      <section className="chat-panel">
        <header className="chat-header">
          <div className="chat-agent">
            <div className="assistant-icon">AI</div>
            <div><h2>HireFlow AI</h2><p>Recruitment assistant</p></div>
          </div>
          <button type="button" className="secondary-button" onClick={clearChat}>Clear chat</button>
        </header>

        {error && <div className="chat-error" role="alert">{error}</div>}

        <div className="chat-messages" aria-live="polite">
          {messages.map((message, index) => (
            <div key={`${message.role}-${index}`} className={`chat-message ${message.role}`}>
              <div className="message-avatar">{message.role === 'user' ? 'You' : 'AI'}</div>
              <div className="message-bubble">
                <span>{message.content}</span>
                {message.role === 'model' && message.sources?.length > 0 && (
                  <div className="message-sources">
                    <strong>Sources</strong>
                    {message.sources.map((source) => <span key={source}>{source}</span>)}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className="chat-message model">
              <div className="message-avatar">AI</div>
              <div className="message-bubble typing-bubble"><span /><span /><span /></div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <form className="chat-compose" onSubmit={sendMessage}>
          <input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Ask about recruiting workflows, interviews or job descriptions..."
            aria-label="Chat message"
            maxLength={10000}
          />
          <button type="submit" className="primary-button" disabled={!input.trim() || loading}>{loading ? 'Sending...' : 'Send'}</button>
        </form>

        <div className="document-upload">
          <input
            type="file"
            accept=".pdf,.doc,.docx"
            onChange={handleDocumentUpload}
            ref={documentInputRef}
            disabled={documentLoading}
            aria-label="Upload document"
          />
          {documentLoading && <span>Uploading document...</span>}
        </div>

        <div className="action-buttons">
          {messages.length > 1 && messages[messages.length - 1].role === 'model' && (
            <>
              <button
                type="button"
                className="primary-button"
                onClick={() => handleAction(messages[messages.length - 1].id, true)}
                disabled={actionLoadingId !== null}
              >
                {actionLoadingId !== null ? 'Confirming...' : 'Confirm'}
              </button>
              <button
                type="button"
                className="secondary-button"
                onClick={() => handleAction(messages[messages.length - 1].id, false)}
                disabled={actionLoadingId !== null}
              >
                {actionLoadingId !== null ? 'Rejecting...' : 'Reject'}
              </button>
            </>
          )}
        </div>
      </section>
    </Layout>
  );
}
