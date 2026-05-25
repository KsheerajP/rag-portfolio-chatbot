export function TypingIndicator() {
  return (
    <div className="inline-flex items-center gap-1.5 py-1.5 px-1">
      <span className="w-1.5 h-1.5 rounded-full bg-neutral-400 animate-ripple" />
      <span
        className="w-1.5 h-1.5 rounded-full bg-neutral-400 animate-ripple"
        style={{ animationDelay: "0.15s" }}
      />
      <span
        className="w-1.5 h-1.5 rounded-full bg-neutral-400 animate-ripple"
        style={{ animationDelay: "0.3s" }}
      />
    </div>
  );
}
