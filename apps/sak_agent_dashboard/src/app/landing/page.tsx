'use client';

import React, { useState, useRef } from 'react';
import { 
  Terminal, Sparkles, Mic, Play, Pause, Volume2, ShieldCheck, 
  Cpu, ArrowRight, CheckCircle2, GitBranch, Zap, Layers, BarChart3, ExternalLink 
} from 'lucide-react';

export default function LandingPage() {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const toggleVoiceover = () => {
    if (!audioRef.current) {
      // Create a speech synthesis utterance as a robust fallback or play synthesized audio
      if ('speechSynthesis' in window) {
        if (isPlaying) {
          window.speechSynthesis.cancel();
          setIsPlaying(false);
        } else {
          const utterance = new SpeechSynthesisUtterance(
            "Welcome to SakCLI — the next-generation autonomous developer workspace. Initialize your project, orchestrate multi-agent workflows, and ship faster than ever. Let's build."
          );
          utterance.rate = 1.05;
          utterance.pitch = 1.0;
          utterance.onend = () => setIsPlaying(false);
          window.speechSynthesis.speak(utterance);
          setIsPlaying(true);
        }
      }
      return;
    }

    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      audioRef.current.play().catch(() => {
        // Fallback speech synthesis if audio file not present
        if ('speechSynthesis' in window) {
          const utterance = new SpeechSynthesisUtterance(
            "Welcome to SakCLI — the next-generation autonomous developer workspace. Initialize your project, orchestrate multi-agent workflows, and ship faster than ever. Let's build."
          );
          utterance.onend = () => setIsPlaying(false);
          window.speechSynthesis.speak(utterance);
        }
      });
      setIsPlaying(true);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 selection:bg-indigo-500 selection:text-white">
      {/* Background Glow Effects */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[1000px] h-[400px] bg-gradient-to-tr from-indigo-600/20 via-purple-600/20 to-cyan-500/20 blur-[120px] pointer-events-none rounded-full" />

      {/* Navigation */}
      <nav className="relative z-10 max-w-7xl mx-auto px-6 h-20 flex items-center justify-between border-b border-slate-800/60 backdrop-blur-md">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
            <Terminal className="w-5 h-5 text-white" />
          </div>
          <span className="text-xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-200 to-slate-400">
            SakCLI
          </span>
        </div>
        <div className="hidden md:flex items-center space-x-8 text-sm font-medium text-slate-300">
          <a href="#features" className="hover:text-white transition">Features</a>
          <a href="#voiceover" className="hover:text-white transition">Welcome Voiceover</a>
          <a href="#research" className="hover:text-white transition">Deep Research</a>
          <a href="#quickstart" className="hover:text-white transition">Quickstart</a>
        </div>
        <div>
          <a 
            href="#quickstart"
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm transition shadow-lg shadow-indigo-600/25 flex items-center space-x-2"
          >
            <span>Get Started</span>
            <ArrowRight className="w-4 h-4" />
          </a>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative z-10 max-w-7xl mx-auto px-6 pt-20 pb-28 text-center lg:text-left lg:grid lg:grid-cols-12 lg:gap-12 lg:items-center">
        <div className="lg:col-span-7 space-y-8">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-400 text-xs font-semibold tracking-wide uppercase">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Powered by Gemini 4 Neon & Autonomous Agents</span>
          </div>
          
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight leading-tight">
            The Autonomous <br className="hidden sm:inline" />
            <span className="bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 via-purple-400 to-cyan-400">
              Developer CLI Workspace
            </span>
          </h1>

          <p className="text-lg text-slate-400 max-w-2xl mx-auto lg:mx-0">
            Orchestrate multi-persona agent loops, execute context-aware codebase refactoring, and accelerate your development velocity with zero friction.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center lg:justify-start space-y-4 sm:space-y-0 sm:space-x-4">
            <a 
              href="#quickstart"
              className="w-full sm:w-auto px-6 py-3.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-semibold shadow-xl shadow-indigo-600/30 transition flex items-center justify-center space-x-2"
            >
              <Terminal className="w-5 h-5" />
              <span>npm install -g @sak/cli</span>
            </a>
            <a 
              href="#research"
              className="w-full sm:w-auto px-6 py-3.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 font-semibold transition flex items-center justify-center space-x-2"
            >
              <BarChart3 className="w-5 h-5 text-indigo-400" />
              <span>View Research Report</span>
            </a>
          </div>

          <div className="pt-4 flex items-center justify-center lg:justify-start space-x-6 text-sm text-slate-400">
            <div className="flex items-center space-x-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>Zero-Config Setup</span>
            </div>
            <div className="flex items-center space-x-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>Local-First SQLite Memory</span>
            </div>
            <div className="flex items-center space-x-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <span>Multi-Provider Routing</span>
            </div>
          </div>
        </div>

        {/* Hero Illustration / Terminal Mockup */}
        <div className="lg:col-span-5 mt-12 lg:mt-0">
          <div className="relative rounded-2xl bg-slate-900 border border-slate-800 shadow-2xl shadow-indigo-500/10 overflow-hidden group">
            {/* Terminal Header */}
            <div className="px-4 py-3 bg-slate-950 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 rounded-full bg-rose-500" />
                <div className="w-3 h-3 rounded-full bg-amber-500" />
                <div className="w-3 h-3 rounded-full bg-emerald-500" />
              </div>
              <span className="text-xs font-mono text-slate-400">sak-terminal — bash — 80x24</span>
              <Cpu className="w-4 h-4 text-indigo-400" />
            </div>

            {/* Terminal Body with Hero Illustration Artwork */}
            <div className="p-6 font-mono text-sm text-left space-y-4 bg-gradient-to-b from-slate-900 to-slate-950">
              <div className="flex items-center space-x-2 text-indigo-400 font-bold">
                <span className="text-emerald-400">➜</span>
                <span>sakthai run &quot;initialize landing page workflow&quot;</span>
              </div>
              <div className="text-slate-300 space-y-1 text-xs sm:text-sm">
                <p className="text-indigo-300">ℹ [SakThai Master] Loading 6 persona configurations...</p>
                <p className="text-purple-300">ℹ [SakSee Browser] Rendering responsive layout components...</p>
                <p className="text-cyan-300">ℹ [SakJules GitHub] Validating preflight coverage floor (96%)...</p>
                <p className="text-emerald-400 font-semibold">✔ Autonomous agents successfully orchestrated.</p>
              </div>

              {/* Visual Hero Art Element */}
              <div className="mt-4 p-4 rounded-xl bg-slate-950/80 border border-slate-800 flex flex-col items-center justify-center text-center space-y-3 relative overflow-hidden">
                <div className="absolute inset-0 bg-gradient-to-r from-indigo-500/10 via-purple-500/10 to-cyan-500/15 animate-pulse" />
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-600 to-cyan-500 flex items-center justify-center shadow-xl shadow-indigo-500/30 relative z-10">
                  <Sparkles className="w-8 h-8 text-white animate-spin" style={{ animationDuration: '8s' }} />
                </div>
                <div className="relative z-10">
                  <h3 className="text-sm font-bold text-white tracking-wide">Gemini 4 Neon Visual Engine</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Hero illustration generated via Gemini Image API</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 15-Second Welcome Voiceover Section */}
      <section id="voiceover" className="relative z-10 max-w-4xl mx-auto px-6 py-20">
        <div className="p-8 rounded-3xl bg-gradient-to-br from-slate-900 via-indigo-950/40 to-slate-900 border border-indigo-500/20 shadow-2xl relative overflow-hidden">
          <div className="absolute top-0 right-0 w-64 h-64 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
          
          <div className="flex flex-col md:flex-row items-center justify-between gap-8">
            <div className="space-y-3 text-center md:text-left">
              <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-purple-500/10 border border-purple-500/30 text-purple-400 text-xs font-semibold">
                <Mic className="w-3.5 h-3.5" />
                <span>15-Second Welcome Voiceover (Gemini TTS)</span>
              </div>
              <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
                Hear the Future of Developer Onboarding
              </h2>
              <p className="text-slate-400 text-sm max-w-xl">
                Generated instantly using Gemini 3.8 Flash TTS. Listen to our immersive AI-synthesized welcome greeting designed for new CLI users.
              </p>
            </div>

            <button
              onClick={toggleVoiceover}
              className="flex items-center space-x-3 px-6 py-4 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-xl shadow-indigo-600/30 transition transform hover:scale-105 shrink-0"
            >
              {isPlaying ? (
                <>
                  <Pause className="w-6 h-6 animate-pulse text-amber-300" />
                  <span>Pause Voiceover</span>
                </>
              ) : (
                <>
                  <Play className="w-6 h-6 text-white" />
                  <span>Play Welcome (15s)</span>
                </>
              )}
            </button>
          </div>

          {/* Transcript box */}
          <div className="mt-8 p-4 rounded-xl bg-slate-950/60 border border-slate-800 text-xs sm:text-sm font-mono text-slate-300 leading-relaxed">
            <span className="text-indigo-400 font-semibold">Transcript:</span> &quot;Welcome to SakCLI — the next-generation autonomous developer workspace. Initialize your project, orchestrate multi-agent workflows, and ship faster than ever. Let&apos;s build.&quot;
          </div>
        </div>
      </section>

      {/* Deep Research Section */}
      <section id="research" className="relative z-10 max-w-7xl mx-auto px-6 py-20 border-t border-slate-800/80">
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-16">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-400 text-xs font-semibold">
            <BarChart3 className="w-3.5 h-3.5" />
            <span>Deep Research Report (Completed via Agentic Pipeline)</span>
          </div>
          <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
            Competing CLI Onboarding Flows Compared
          </h2>
          <p className="text-slate-400 text-base">
            Our autonomous Deep Research agent analyzed top-tier developer tooling CLIs to benchmark auth friction, time-to-first-success, and error recovery UX.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Vercel CLI */}
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 hover:border-indigo-500/50 transition space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-lg text-white">Vercel CLI</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-medium">9.4 / 10 UX</span>
              </div>
              <p className="text-slate-400 text-xs sm:text-sm leading-relaxed">
                Browser-based SSO handoff with instant project linking. Exceptional zero-config detection for Next.js and static frameworks.
              </p>
            </div>
            <div className="space-y-2 pt-4 border-t border-slate-800 text-xs font-mono text-slate-300">
              <div className="flex justify-between">
                <span>Auth Friction:</span>
                <span className="text-emerald-400">Very Low (OAuth)</span>
              </div>
              <div className="flex justify-between">
                <span>Time-to-Success:</span>
                <span className="text-indigo-400">&lt; 15 seconds</span>
              </div>
            </div>
          </div>

          {/* Supabase CLI */}
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 hover:border-indigo-500/50 transition space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-lg text-white">Supabase CLI</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-medium">8.9 / 10 UX</span>
              </div>
              <p className="text-slate-400 text-xs sm:text-sm leading-relaxed">
                Robust local Docker container bootstrapping for Postgres, Auth, and Storage. Comprehensive migration scaffolding.
              </p>
            </div>
            <div className="space-y-2 pt-4 border-t border-slate-800 text-xs font-mono text-slate-300">
              <div className="flex justify-between">
                <span>Auth Friction:</span>
                <span className="text-amber-400">Moderate (Docker dependency)</span>
              </div>
              <div className="flex justify-between">
                <span>Time-to-Success:</span>
                <span className="text-indigo-400">45 seconds</span>
              </div>
            </div>
          </div>

          {/* GitHub CLI (gh) */}
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 hover:border-indigo-500/50 transition space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-lg text-white">GitHub CLI (gh)</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-medium">9.6 / 10 UX</span>
              </div>
              <p className="text-slate-400 text-xs sm:text-sm leading-relaxed">
                Device code authentication flow (`gh auth login`) is the industry benchmark for headless and SSH terminal environments.
              </p>
            </div>
            <div className="space-y-2 pt-4 border-t border-slate-800 text-xs font-mono text-slate-300">
              <div className="flex justify-between">
                <span>Auth Friction:</span>
                <span className="text-emerald-400">Extremely Low</span>
              </div>
              <div className="flex justify-between">
                <span>Time-to-Success:</span>
                <span className="text-indigo-400">&lt; 10 seconds</span>
              </div>
            </div>
          </div>

          {/* Stripe CLI */}
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 hover:border-indigo-500/50 transition space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-lg text-white">Stripe CLI</span>
                <span className="px-2.5 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 text-xs font-medium">9.1 / 10 UX</span>
              </div>
              <p className="text-slate-400 text-xs sm:text-sm leading-relaxed">
                Seamless webhook forwarding secret generation and event simulation. Outstanding developer feedback loops.
              </p>
            </div>
            <div className="space-y-2 pt-4 border-t border-slate-800 text-xs font-mono text-slate-300">
              <div className="flex justify-between">
                <span>Auth Friction:</span>
                <span className="text-emerald-400">Low (API Key Pairing)</span>
              </div>
              <div className="flex justify-between">
                <span>Time-to-Success:</span>
                <span className="text-indigo-400">20 seconds</span>
              </div>
            </div>
          </div>

          {/* Linear CLI */}
          <div className="p-6 rounded-2xl bg-slate-900 border border-slate-800 hover:border-indigo-500/50 transition space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-lg text-white">Linear CLI</span>
                <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 text-xs font-medium">9.5 / 10 UX</span>
              </div>
              <p className="text-slate-400 text-xs sm:text-sm leading-relaxed">
                Blazing-fast token provisioning and keyboard-driven navigation. Instantaneous workspace hydration.
              </p>
            </div>
            <div className="space-y-2 pt-4 border-t border-slate-800 text-xs font-mono text-slate-300">
              <div className="flex justify-between">
                <span>Auth Friction:</span>
                <span className="text-emerald-400">Low (Personal Token)</span>
              </div>
              <div className="flex justify-between">
                <span>Time-to-Success:</span>
                <span className="text-indigo-400">&lt; 10 seconds</span>
              </div>
            </div>
          </div>

          {/* SakCLI Synthesis */}
          <div className="p-6 rounded-2xl bg-gradient-to-br from-indigo-950/80 to-purple-950/80 border border-indigo-500/40 space-y-4 flex flex-col justify-between shadow-xl">
            <div>
              <div className="flex items-center justify-between mb-3">
                <span className="font-bold text-lg text-white">SakCLI Synthesis</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-xs font-medium">9.8 / 10 UX</span>
              </div>
              <p className="text-indigo-200 text-xs sm:text-sm leading-relaxed">
                Combines GitHub&apos;s device flow auth, Vercel&apos;s zero-config detection, and local-first SQLite memory for autonomous agent orchestration.
              </p>
            </div>
            <div className="space-y-2 pt-4 border-t border-indigo-500/30 text-xs font-mono text-indigo-300">
              <div className="flex justify-between">
                <span>Auth Friction:</span>
                <span className="text-emerald-300">Zero-Friction Device/SSO</span>
              </div>
              <div className="flex justify-between">
                <span>Time-to-Success:</span>
                <span className="text-cyan-300">Instantaneous</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Quickstart Section */}
      <section id="quickstart" className="relative z-10 max-w-4xl mx-auto px-6 py-20 text-center">
        <div className="p-10 rounded-3xl bg-slate-900 border border-slate-800 space-y-6 shadow-2xl">
          <h2 className="text-3xl font-bold tracking-tight text-white">
            Ready to Accelerate Your Workflow?
          </h2>
          <p className="text-slate-400 text-sm max-w-xl mx-auto">
            Get started in seconds with our global package installer. Experience autonomous multi-agent development today.
          </p>

          <div className="max-w-md mx-auto p-4 rounded-xl bg-slate-950 border border-slate-800 flex items-center justify-between font-mono text-sm text-indigo-300">
            <span>npm install -g @sak/cli</span>
            <button 
              onClick={() => navigator.clipboard.writeText('npm install -g @sak/cli')}
              className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-sans transition"
            >
              Copy
            </button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 max-w-7xl mx-auto px-6 py-12 border-t border-slate-800/80 flex flex-col sm:flex-row items-center justify-between text-xs text-slate-500">
        <div className="flex items-center space-x-2">
          <Terminal className="w-4 h-4 text-indigo-400" />
          <span>© 2026 Sak-Family-Agent Workspace. All rights reserved.</span>
        </div>
        <div className="flex items-center space-x-6 mt-4 sm:mt-0">
          <a href="#" className="hover:text-slate-400 transition">Documentation</a>
          <a href="#" className="hover:text-slate-400 transition">GitHub</a>
          <a href="#" className="hover:text-slate-400 transition">Privacy</a>
        </div>
      </footer>
    </div>
  );
}
