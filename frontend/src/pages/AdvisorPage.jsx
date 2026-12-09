import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Loader2,
  MessageSquareHeart,
  Send,
  Sparkles,
  Trash2,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { resolveMediaUrl } from "../services/apiClient";
import {
  clearAdvisorHistory,
  fetchAdvisorHistory,
  sendAdvisorMessage,
} from "../services/advisorApi";

const STARTER_PROMPTS = [
  "What should I wear to a college party?",
  "Suggest three outfits using my existing clothes",
  "Which colors match my black jeans?",
  "Suggest an interview outfit",
  "How can I style my denim jacket differently?",
];

export default function AdvisorPage() {
  const { profile } = useAuth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoadingHistory(true);
      try {
        const data = await fetchAdvisorHistory();
        if (active) setMessages(data || []);
      } catch (err) {
        if (active) setError(err.message || "Could not load conversation history.");
      } finally {
        if (active) setLoadingHistory(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const handleSend = async (promptText) => {
    const text = (promptText ?? input).trim();
    if (!text || sending) return;

    const userMsg = {
      role: "user",
      content: text,
      referenced_items: [],
      follow_up_prompts: [],
    };
    const nextHistory = [...messages, userMsg];
    setMessages(nextHistory);
    if (!promptText) setInput("");
    setSending(true);
    setError(null);

    try {
      const res = await sendAdvisorMessage(
        text,
        messages,
        profile?.preferences?.default_city || null
      );
      const assistantMsg = {
        role: "assistant",
        content: res.reply,
        referenced_items: res.referenced_items || [],
        follow_up_prompts: res.follow_up_prompts || [],
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setError(err.message || "Failed to reach AI Fashion Advisor.");
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    if (!messages.length) return;
    try {
      await clearAdvisorHistory();
      setMessages([]);
    } catch (err) {
      setError(err.message || "Failed to clear chat history.");
    }
  };

  return (
    <div className="max-w-4xl mx-auto flex flex-col h-[calc(100vh-8rem)] space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100/80 text-amber-900 dark:bg-amber-400/15 dark:text-amber-300 mb-2">
            <Sparkles className="w-3.5 h-3.5" />
            Wardrobe-Grounded Stylist Chat
          </div>
          <h1 className="font-serif text-3xl font-bold text-stone-900 dark:text-white">
            AI Fashion Advisor
          </h1>
        </div>

        {messages.length > 0 && (
          <button
            type="button"
            onClick={handleClear}
            className="inline-flex items-center gap-1.5 self-start px-3.5 py-2 rounded-xl border border-stone-200 dark:border-zinc-700 text-xs font-medium text-stone-600 dark:text-zinc-300 hover:bg-stone-100 dark:hover:bg-zinc-800 transition"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear Chat
          </button>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2 p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 text-rose-700 dark:text-rose-300 text-sm">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Messages Container */}
      <div className="flex-1 overflow-y-auto rounded-3xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-5 space-y-5">
        {loadingHistory ? (
          <div className="flex items-center justify-center h-full text-sm text-stone-500">
            Loading conversation...
          </div>
        ) : messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center space-y-5 px-4">
            <span className="p-4 rounded-2xl bg-amber-100/70 dark:bg-amber-400/15 text-amber-800 dark:text-amber-300">
              <MessageSquareHeart className="w-8 h-8" />
            </span>
            <div className="space-y-1.5 max-w-md">
              <h2 className="font-serif text-xl font-semibold text-stone-900 dark:text-white">
                Ask StyleMate Anything About Your Closet
              </h2>
              <p className="text-sm text-stone-500 dark:text-zinc-400">
                Your advisor inspects your actual uploaded garments and style preferences to answer
                every question.
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-2 max-w-xl">
              {STARTER_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => handleSend(prompt)}
                  className="px-3.5 py-2 rounded-full text-xs font-medium border border-stone-200 dark:border-zinc-700 text-stone-700 dark:text-zinc-300 hover:bg-stone-100 dark:hover:bg-zinc-800 transition"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"} space-y-2.5`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                  msg.role === "user"
                    ? "bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950"
                    : "bg-stone-100 dark:bg-zinc-800 text-stone-800 dark:text-zinc-100"
                }`}
              >
                {msg.content}
              </div>

              {/* Hydrated Wardrobe Items Referenced by the Advisor */}
              {msg.role === "assistant" && msg.referenced_items?.length > 0 && (
                <div className="flex flex-wrap gap-2.5 max-w-[90%]">
                  {msg.referenced_items.map((item) => (
                    <Link
                      key={item.id}
                      to="/wardrobe"
                      className="flex items-center gap-2.5 p-2 pr-3 rounded-xl border border-stone-200 dark:border-zinc-700 bg-stone-50 dark:bg-zinc-950 hover:border-amber-400 transition"
                    >
                      <div className="w-10 h-10 rounded-lg bg-stone-200 dark:bg-zinc-800 overflow-hidden shrink-0">
                        {item.image_url && (
                          <img
                            src={resolveMediaUrl(item.image_url)}
                            alt={item.clothing_type}
                            className="w-full h-full object-cover"
                          />
                        )}
                      </div>
                      <div className="text-left">
                        <p className="text-xs font-semibold text-stone-900 dark:text-white">
                          {item.clothing_type}
                        </p>
                        <p className="text-[11px] text-stone-500 dark:text-zinc-400">
                          {item.main_color} • {item.category}
                        </p>
                      </div>
                    </Link>
                  ))}
                </div>
              )}

              {/* Follow-up Prompts */}
              {msg.role === "assistant" &&
                idx === messages.length - 1 &&
                msg.follow_up_prompts?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {msg.follow_up_prompts.map((fp) => (
                      <button
                        key={fp}
                        type="button"
                        onClick={() => handleSend(fp)}
                        className="px-3 py-1 rounded-full text-xs border border-amber-200 dark:border-amber-900/60 bg-amber-50/70 dark:bg-amber-950/30 text-amber-900 dark:text-amber-300 hover:opacity-80 transition"
                      >
                        {fp}
                      </button>
                    ))}
                  </div>
                )}
            </div>
          ))
        )}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-stone-500 dark:text-zinc-400">
            <Loader2 className="w-4 h-4 animate-spin text-amber-500" />
            StyleMate AI is checking your wardrobe...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="flex gap-2.5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask e.g. 'What should I wear to a college party?'"
          className="flex-1 px-4 py-3 rounded-2xl border border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 text-sm focus:outline-none focus:ring-2 focus:ring-amber-400"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex items-center gap-2 px-5 py-3 rounded-2xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-sm font-medium hover:opacity-90 disabled:opacity-50 transition"
        >
          <Send className="w-4 h-4" />
          Send
        </button>
      </form>
    </div>
  );
}
