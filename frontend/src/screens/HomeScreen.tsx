export function HomeScreen() {
  return (
    <div className="h-full flex flex-col items-center justify-center">
      <div className="max-w-xl text-center bg-black/40 border border-white/10 rounded-3xl px-10 py-10 shadow-[0_20px_60px_rgba(0,0,0,0.6)]">
        <div className="text-5xl md:text-6xl font-semibold italic tracking-[0.35em] mb-4">
          PRES
        </div>
        <div className="text-lg text-slate-200 font-['Times New Roman',_serif] mb-4">
          Player Recommendation &amp; Evaluation System
        </div>
        <p className="text-slate-400 text-sm leading-relaxed">
          An intelligent scouting and squad-building assistant that blends
          performance data, stylistic profiling and LLM-powered reports to help
          MLS teams identify weaknesses and recruit the right players.
        </p>
      </div>
    </div>
  );
}
