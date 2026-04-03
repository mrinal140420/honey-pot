import { Link } from "react-router-dom";
import { ShieldCheck, Activity, Zap, BarChart3, CheckCircle2 } from "lucide-react";

const BASE = "/projects/honeyshield";

const FEATURES = [
  {
    title: "Real-time Monitoring",
    copy: "Monitor honeypot activities with live dashboards and instant threat detection.",
    icon: Activity,
  },
  {
    title: "Advanced Analytics",
    copy: "Analyze attack patterns with ML-driven scoring and behavioral insights.",
    icon: BarChart3,
  },
  {
    title: "Fast Response",
    copy: "Reduce detection to response time with actionable intelligence and reporting.",
    icon: Zap,
  },
];

const BENEFITS = [
  "24/7 honeypot monitoring and threat detection",
  "Multi-role access control with granular permissions",
  "Comprehensive audit logs and compliance reporting",
  "REST API for integration with existing tools",
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-800 to-slate-900 text-slate-50">
      {/* Header */}
      <header className="sticky top-0 z-50 backdrop-blur-sm border-b border-slate-700/40 bg-slate-900/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-blue-600">
              <ShieldCheck className="h-6 w-6 text-white" />
            </div>
            <h1 className="text-xl font-bold text-white">HoneyShield</h1>
          </div>
          <Link
            to={`${BASE}/login`}
            className="px-4 py-2 text-sm font-semibold text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition"
          >
            Sign In
          </Link>
        </div>
      </header>

      {/* Hero Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          <div>
            <h2 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-white mb-6">
              Enterprise Threat Intelligence, Simplified
            </h2>
            <p className="text-lg text-slate-300 mb-8 leading-relaxed">
              Detect, analyze, and respond to threats in real-time. HoneyShield brings your honeypot data into a unified SOC dashboard.
            </p>
            <Link
              to={`${BASE}/login`}
              className="inline-flex items-center gap-2 px-6 py-3 text-base font-semibold text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition"
            >
              Get Started
              <span>→</span>
            </Link>
          </div>
          <div className="relative">
            <div className="aspect-square rounded-2xl bg-gradient-to-br from-blue-600/20 to-cyan-600/20 border border-blue-500/30 flex items-center justify-center">
              <div className="text-center">
                <ShieldCheck className="h-24 w-24 text-blue-400 mx-auto mb-4" />
                <p className="text-slate-300 text-lg">Real-time Threat Monitoring</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <h3 className="text-3xl font-bold text-white mb-12 text-center">Key Features</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {FEATURES.map(({ title, copy, icon: Icon }) => (
            <div
              key={title}
              className="p-6 rounded-xl bg-slate-800/50 border border-slate-700 hover:border-blue-600/50 transition"
            >
              <div className="w-12 h-12 rounded-lg bg-blue-600/20 flex items-center justify-center mb-4">
                <Icon className="h-6 w-6 text-blue-400" />
              </div>
              <h4 className="text-lg font-semibold text-white mb-2">{title}</h4>
              <p className="text-slate-400 text-sm">{copy}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Benefits Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <h3 className="text-3xl font-bold text-white mb-12 text-center">Why HoneyShield?</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {BENEFITS.map((benefit, idx) => (
            <div key={idx} className="flex items-start gap-4">
              <CheckCircle2 className="h-6 w-6 text-blue-400 shrink-0 mt-1" />
              <p className="text-slate-300">{benefit}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="bg-gradient-to-r from-blue-600 to-cyan-600 rounded-2xl p-8 sm:p-12 text-center">
          <h3 className="text-3xl sm:text-4xl font-bold text-white mb-4">Ready to monitor threats?</h3>
          <p className="text-blue-100 mb-8 text-lg">Sign in to your SOC workspace and start analyzing attack patterns today.</p>
          <Link
            to={`${BASE}/login`}
            className="inline-flex items-center gap-2 px-8 py-3 text-lg font-semibold text-blue-600 bg-white rounded-lg hover:bg-slate-100 transition"
          >
            Sign In Now
            <span>→</span>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-700/40 bg-slate-950">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 text-center text-slate-400 text-sm">
          <p>HoneyShield © {new Date().getFullYear()} • Enterprise Threat Intelligence</p>
        </div>
      </footer>
    </div>
  );
}
