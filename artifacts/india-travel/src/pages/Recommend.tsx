import { useState } from "react";
import { useLocation } from "wouter";
import { motion } from "framer-motion";
import { DollarSign, IndianRupee, Map, Compass, TreePine, Castle, Sun, CloudRain, Snowflake, Leaf } from "lucide-react";
import { PageTransition } from "../components/layout/PageTransition";

const budgets = [
  { id: "Low", icon: DollarSign, label: "Budget-Friendly" },
  { id: "Medium", icon: IndianRupee, label: "Comfortable" },
  { id: "High", icon: IndianRupee, label: "Luxury" }
];

const interests = [
  { id: "Beach", icon: Map, label: "Beach" },
  { id: "Adventure", icon: Compass, label: "Adventure" },
  { id: "Nature", icon: TreePine, label: "Nature" },
  { id: "Heritage", icon: Castle, label: "Heritage" }
];

const seasons = [
  { id: "Summer", icon: Sun, label: "Summer" },
  { id: "Monsoon", icon: CloudRain, label: "Monsoon" },
  { id: "Winter", icon: Snowflake, label: "Winter" },
  { id: "Spring", icon: Leaf, label: "Spring" }
];

export function Recommend() {
  const [, setLocation] = useLocation();
  const [budget, setBudget] = useState("Medium");
  const [interest, setInterest] = useState("Heritage");
  const [season, setSeason] = useState("Winter");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams({ budget, interest, season });
    setLocation(`/results?${params.toString()}`);
  };

  const getBackgroundClass = () => {
    switch (interest) {
      case "Beach": return "bg-gradient-beach";
      case "Adventure": return "bg-gradient-adventure";
      case "Nature": return "bg-gradient-nature";
      case "Heritage": return "bg-gradient-heritage";
      default: return "bg-background";
    }
  };

  return (
    <PageTransition>
      <div className={`min-h-screen pt-24 pb-12 flex flex-col items-center justify-center transition-colors duration-700 ${getBackgroundClass()}`}>
        <div className="absolute inset-0 bg-background/60 backdrop-blur-[2px]" />
        
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="relative z-10 w-full max-w-3xl px-6"
        >
          <div className="text-center mb-10">
            <h1 className="text-4xl md:text-5xl font-bold text-white mb-4 drop-shadow-md">
              Discover Your Journey
            </h1>
            <p className="text-lg text-white/90">
              Tell us what you're looking for, and our AI will find the perfect destination.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="glass p-8 md:p-10 rounded-3xl shadow-2xl space-y-10 border border-white/10">
            
            {/* Budget */}
            <div>
              <label className="block text-sm font-medium text-white/80 uppercase tracking-wider mb-4">
                What is your budget?
              </label>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {budgets.map((b) => (
                  <button
                    key={b.id}
                    type="button"
                    onClick={() => setBudget(b.id)}
                    className={`flex items-center justify-center gap-2 p-4 rounded-xl transition-all duration-300 ${
                      budget === b.id 
                        ? "bg-primary text-primary-foreground shadow-glow-heritage scale-105" 
                        : "bg-white/5 text-white hover:bg-white/10"
                    }`}
                  >
                    <b.icon className="w-5 h-5" />
                    <span className="font-semibold">{b.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Interest */}
            <div>
              <label className="block text-sm font-medium text-white/80 uppercase tracking-wider mb-4">
                What excites you?
              </label>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {interests.map((i) => (
                  <button
                    key={i.id}
                    type="button"
                    onClick={() => setInterest(i.id)}
                    className={`flex flex-col items-center justify-center gap-3 p-6 rounded-xl transition-all duration-300 ${
                      interest === i.id 
                        ? "bg-primary text-primary-foreground shadow-glow-heritage scale-105" 
                        : "bg-white/5 text-white hover:bg-white/10"
                    }`}
                  >
                    <i.icon className="w-8 h-8" />
                    <span className="font-semibold">{i.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Season */}
            <div>
              <label className="block text-sm font-medium text-white/80 uppercase tracking-wider mb-4">
                When are you traveling?
              </label>
              <div className="relative">
                <select
                  value={season}
                  onChange={(e) => setSeason(e.target.value)}
                  className="w-full bg-white/5 border border-white/10 text-white rounded-xl p-4 appearance-none focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all"
                >
                  {seasons.map((s) => (
                    <option key={s.id} value={s.id} className="bg-card text-foreground">
                      {s.label}
                    </option>
                  ))}
                </select>
                <div className="absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-white/50">
                  <Compass className="w-5 h-5" />
                </div>
              </div>
            </div>

            <button
              type="submit"
              className="w-full bg-primary text-primary-foreground hover:bg-primary/90 hover:shadow-glow-heritage py-5 rounded-xl text-lg font-bold transition-all transform hover:scale-[1.02]"
              data-testid="button-get-recommendations"
            >
              Get Recommendations
            </button>
          </form>
        </motion.div>
      </div>
    </PageTransition>
  );
}
