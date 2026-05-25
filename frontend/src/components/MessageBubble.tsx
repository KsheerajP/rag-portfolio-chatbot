import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { resolveApiUrl, type EvalMetrics as EvalMetricsType, type Source } from "../api/chat";
import { EvalMetricsBar } from "./EvalMetrics";
import { FollowupChips } from "./FollowupChips";
import { SourceCards } from "./SourceCard";
import { TypingIndicator } from "./TypingIndicator";

export interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  metrics?: EvalMetricsType;
  followups?: string[];
}

function BotAvatar() {
  return (
    <div className="shrink-0 w-8 h-8 rounded-xl bg-gradient-brand grid place-items-center shadow-glow">
      <svg viewBox="0 0 24 24" fill="none" className="w-4 h-4 text-white">
        <path
          d="M12 2L2 7v7l10 5 10-5V7L12 2z"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

function UserAvatar() {
  return (
    <div className="shrink-0 w-8 h-8 rounded-xl bg-neutral-800 border border-white/10 grid place-items-center">
      <svg viewBox="0 0 24 24" fill="none" className="w-4 h-4 text-neutral-300">
        <path
          d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

interface BubbleProps {
  msg: Message;
  onPickFollowup?: (q: string) => void;
  disabled?: boolean;
}

export function MessageBubble({ msg, onPickFollowup, disabled }: BubbleProps) {
  const isUser = msg.role === "user";
  const isPending = !isUser && !msg.content;

  return (
    <div
      className={`group flex gap-3 mb-5 animate-message-in ${
        isUser ? "flex-row-reverse" : "flex-row"
      }`}
    >
      {isUser ? <UserAvatar /> : <BotAvatar />}

      <div className={`flex flex-col min-w-0 ${isUser ? "items-end" : "items-start"} max-w-[85%] sm:max-w-[78%]`}>
        <div className="text-[11px] text-neutral-500 px-1 mb-1 font-medium">
          {isUser ? "You" : "Portfolio Bot"}
        </div>

        <div
          className={`rounded-2xl px-4 py-3 text-[15px] leading-relaxed ${
            isUser
              ? "bg-gradient-brand text-white shadow-glow rounded-tr-md"
              : "bg-neutral-900/60 border border-white/10 text-neutral-100 backdrop-blur-sm rounded-tl-md"
          }`}
        >
          {isPending ? (
            <TypingIndicator />
          ) : isUser ? (
            <div className="whitespace-pre-wrap">{msg.content}</div>
          ) : (
            <div className="markdown-body">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  a: ({ href, children, ...rest }) => (
                    <a
                      href={href ? resolveApiUrl(href) : undefined}
                      target="_blank"
                      rel="noreferrer"
                      {...rest}
                    >
                      {children}
                    </a>
                  ),
                }}
              >
                {msg.content}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {!isUser && !isPending && msg.followups && msg.followups.length > 0 && onPickFollowup && (
          <div className="w-full mt-3">
            <FollowupChips
              suggestions={msg.followups}
              onPick={onPickFollowup}
              disabled={disabled}
            />
          </div>
        )}
        {!isUser && !isPending && msg.sources && msg.sources.length > 0 && (
          <div className="w-full mt-2">
            <SourceCards sources={msg.sources} />
          </div>
        )}
        {!isUser && !isPending && msg.metrics && (
          <div className="w-full mt-2">
            <EvalMetricsBar metrics={msg.metrics} />
          </div>
        )}
      </div>
    </div>
  );
}
