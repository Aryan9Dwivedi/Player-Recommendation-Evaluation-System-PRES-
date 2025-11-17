// src/screens/HomeScreen.tsx
import presLogo from "../assets/1534935620.svg";

export function HomeScreen() {
  return (
    <div className="h-full flex flex-col items-center justify-center p-8 relative overflow-hidden">
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800;900&family=Inter:wght@300;400;500;600;700;800&display=swap');
        
        @keyframes gradientShift {
          0% { background-position: 0% 50%; }
          50% { background-position: 100% 50%; }
          100% { background-position: 0% 50%; }
        }
        
        .animated-gradient-text-colorful {
          background: linear-gradient(135deg, #00d4ff 0%, #0099ff 25%, #6366f1 50%, #ec4899 75%, #f59e0b 100%);
          background-size: 400% 400%;
          animation: gradientShift 6s ease infinite;
          -webkit-background-clip: text;
          background-clip: text;
          -webkit-text-fill-color: transparent;
        }
        
        .animated-gradient-bg-bright {
          background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(99, 102, 241, 0.1) 25%, rgba(236, 72, 153, 0.1) 50%, rgba(245, 158, 11, 0.1) 75%, rgba(0, 212, 255, 0.1) 100%);
          background-size: 400% 400%;
          animation: gradientShift 10s ease infinite;
        }
        
        .animated-border-gradient-bright {
          background: linear-gradient(135deg, rgba(0, 212, 255, 0.8) 0%, rgba(99, 102, 241, 0.8) 25%, rgba(236, 72, 153, 0.8) 50%, rgba(245, 158, 11, 0.8) 100%);
          background-size: 400% 400%;
          animation: gradientShift 4s ease infinite;
        }
        
        .scale-in {
          animation: scaleIn 0.6s ease-out forwards;
        }
        
        @keyframes scaleIn {
          from { transform: scale(0.95); opacity: 0; }
          to { transform: scale(1); opacity: 1; }
        }
      `}</style>

      {/* Animated background blobs */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 rounded-full blur-3xl animate-pulse animated-gradient-bg-bright opacity-40" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 rounded-full blur-3xl animate-pulse animated-gradient-bg-bright opacity-40" style={{ animationDelay: "2s" }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] rounded-full blur-3xl animated-gradient-bg-bright opacity-30" style={{ animationDelay: "1s" }} />
      </div>

      {/* Main content - NO BOX */}
      <div className="max-w-3xl text-center relative z-10 w-full scale-in">
        
        {/* Logo - BIGGER */}
        <div className="inline-flex items-center justify-center w-32 h-32 mb-6 relative">
          <div className="absolute inset-0 rounded-2xl animated-gradient-bg-bright opacity-30" />
          <img src={presLogo} alt="PRES Logo" className="w-full h-full object-contain drop-shadow-[0_0_30px_rgba(0,212,255,0.5)] relative z-10" />
        </div>

        {/* Title - BIGGER & Colorful */}
        <div className="text-7xl md:text-8xl font-black tracking-[0.35em] mb-3 animated-gradient-text-colorful" style={{ fontFamily: "'Poppins', 'Inter', sans-serif" }}>
          PRES
        </div>
        
        {/* Divider Line */}
        <div className="w-32 h-1 bg-gradient-to-r from-transparent via-slate-400 to-transparent mx-auto mb-6" />
        
        {/* Subtitle */}
        <div className="text-2xl text-slate-300 mb-8 tracking-wide font-light" style={{ fontFamily: "'Inter', sans-serif" }}>
          Player Recommendation & Evaluation System
        </div>

        {/* Tagline */}
        <p className="text-slate-100 text-lg font-medium leading-relaxed mb-12" style={{ fontFamily: "'Inter', sans-serif" }}>
          AI-powered analytics for modern football operations
        </p>

        {/* CTA Button */}
        <button className="relative group/btn px-10 py-4 rounded-full font-semibold text-slate-900 transition-all hover:scale-105 overflow-hidden" style={{ fontFamily: "'Poppins', sans-serif" }}>
          <span className="absolute inset-0 animated-border-gradient-bright" />
          <span className="absolute inset-[1px] bg-slate-100 rounded-full" />
          <span className="relative z-10 flex items-center gap-2 justify-center text-base">
            Get Started 
            <span className="group-hover/btn:translate-x-1 transition-transform">→</span>
          </span>
        </button>
      </div>
    </div>
  );
}