import React, { useState, useRef, useEffect } from 'react';
import { NLQResponse } from './bpmnTypes';
import { bpmnApi } from './bpmnApi';

interface Message {
  role: 'user' | 'assistant';
  text: string;
  response?: NLQResponse;
}

interface Props {
  apiKey: string;
}

const SUGGESTED_QUESTIONS = [
  'Why are approvals slower?',
  'Show me the top bottlenecks',
  'How many errors in the last hour?',
  'What is the current SLA status?',
  'Show me all open anomalies',
];

const NLQueryInterface: React.FC<Props> = ({ apiKey }) => {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      text: "Hi! I'm your process intelligence assistant. Ask me anything about your business processes.",
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendQuestion = async (question: string) => {
    if (!question.trim() || loading) return;
    const q = question.trim();
    setMessages(prev => [...prev, { role: 'user', text: q }]);
    setInput('');
    setLoading(true);
    try {
      const response = await bpmnApi.nlq(apiKey, q);
      setMessages(prev => [
        ...prev,
        { role: 'assistant', text: response.narrative, response },
      ]);
    } catch {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', text: 'Sorry, I could not process that query. Please try again.' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 480 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
        <h3 style={{ margin: 0, fontWeight: 700, fontSize: '1rem', color: '#f1f5f9' }}>
          💬 Natural Language Query
        </h3>
        <span style={{ color: '#475569', fontSize: '0.72rem' }}>Ask in plain English</span>
      </div>

      {/* Suggested questions */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 12 }}>
        {SUGGESTED_QUESTIONS.map(q => (
          <button
            key={q}
            onClick={() => sendQuestion(q)}
            disabled={loading}
            style={{
              padding: '4px 10px',
              background: '#1e293b',
              border: '1px solid #334155',
              borderRadius: 16,
              color: '#94a3b8',
              fontSize: '0.72rem',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
            }}
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        background: '#0f172a',
        borderRadius: 10,
        padding: 16,
        display: 'flex',
        flexDirection: 'column',
        gap: 12,
        marginBottom: 12,
      }}>
        {messages.map((msg, idx) => (
          <div key={idx} style={{
            display: 'flex',
            justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
          }}>
            <div style={{
              maxWidth: '80%',
              background: msg.role === 'user' ? '#1e3a5f' : '#1e293b',
              borderRadius: msg.role === 'user' ? '12px 12px 4px 12px' : '12px 12px 12px 4px',
              padding: '10px 14px',
            }}>
              <p style={{
                margin: 0,
                color: '#e2e8f0',
                fontSize: '0.85rem',
                lineHeight: 1.5,
              }}>
                {msg.text}
              </p>

              {/* NLQ metadata */}
              {msg.response && (
                <div style={{ marginTop: 8 }}>
                  {msg.response.cited_facts.length > 0 && (
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginTop: 6 }}>
                      {msg.response.cited_facts.map((f, i) => (
                        <span key={i} style={{
                          background: '#0f172a',
                          color: '#60a5fa',
                          borderRadius: 4,
                          padding: '1px 6px',
                          fontSize: '0.68rem',
                        }}>
                          {f}
                        </span>
                      ))}
                    </div>
                  )}
                  {msg.response.suggestion && (
                    <div style={{
                      marginTop: 8,
                      padding: '6px 10px',
                      background: '#14532d',
                      borderRadius: 6,
                      color: '#86efac',
                      fontSize: '0.75rem',
                    }}>
                      💡 {msg.response.suggestion}
                    </div>
                  )}
                  <div style={{ marginTop: 6, color: '#475569', fontSize: '0.68rem' }}>
                    Confidence: {(msg.response.confidence * 100).toFixed(0)}% · Intent: {msg.response.intent}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
            <div style={{
              background: '#1e293b',
              borderRadius: '12px 12px 12px 4px',
              padding: '10px 14px',
              color: '#64748b',
              fontSize: '0.85rem',
            }}>
              Thinking…
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div style={{ display: 'flex', gap: 8 }}>
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && sendQuestion(input)}
          placeholder="Ask about your processes…"
          disabled={loading}
          style={{
            flex: 1,
            padding: '10px 14px',
            background: '#1e293b',
            border: '1px solid #334155',
            borderRadius: 8,
            color: '#f1f5f9',
            fontSize: '0.85rem',
            outline: 'none',
          }}
        />
        <button
          onClick={() => sendQuestion(input)}
          disabled={loading || !input.trim()}
          style={{
            padding: '10px 18px',
            background: '#3b82f6',
            border: 'none',
            borderRadius: 8,
            color: '#fff',
            fontWeight: 700,
            cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
            opacity: loading || !input.trim() ? 0.5 : 1,
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
};

export default NLQueryInterface;
