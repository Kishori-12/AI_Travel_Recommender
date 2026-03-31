import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Star, MapPin, Search, SlidersHorizontal, ArrowUpDown } from "lucide-react";
import { PageTransition } from "../components/layout/PageTransition";
import { destinations } from "../data/destinations";

export function Results() {
  const [searchParams] = useState(new URLSearchParams(window.location.search));
  
  const [filters, setFilters] = useState({
    budget: searchParams.get("budget") ? [searchParams.get("budget")!] : [] as string[],
    interest: searchParams.get("interest") ? [searchParams.get("interest")!] : [] as string[],
    season: searchParams.get("season") || ""
  });
  
  const [sortAsc, setSortAsc] = useState(false);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  const toggleFilter = (category: "budget" | "interest", value: string) => {
    setFilters(prev => {
      const current = prev[category];
      const updated = current.includes(value) 
        ? current.filter(item => item !== value)
        : [...current, value];
      return { ...prev, [category]: updated };
    });
  };

  const getFilteredDestinations = () => {
    let filtered = destinations.filter(dest => {
      const matchBudget = filters.budget.length === 0 || filters.budget.includes(dest.budget);
      const matchInterest = filters.interest.length === 0 || filters.interest.includes(dest.type);
      return matchBudget && matchInterest;
    });

    filtered.sort((a, b) => sortAsc ? a.popularity - b.popularity : b.popularity - a.popularity);
    return filtered;
  };

  const results = getFilteredDestinations();
  const hasExactMatch = results.length > 0;
  const displayResults = hasExactMatch ? results : destinations.slice(0, 3); // Fallback

  const getThemeClass = (type: string) => {
    switch (type) {
      case "Beach": return "text-cyan-400 bg-cyan-400/10 border-cyan-400/20";
      case "Adventure": return "text-emerald-400 bg-emerald-400/10 border-emerald-400/20";
      case "Nature": return "text-green-400 bg-green-400/10 border-green-400/20";
      case "Heritage": return "text-amber-500 bg-amber-500/10 border-amber-500/20";
      default: return "text-primary bg-primary/10 border-primary/20";
    }
  };

  return (
    <PageTransition>
      <div className="pt-24 pb-20 min-h-screen bg-background">
        <div className="container mx-auto px-6 md:px-12">
          
          {/* Header */}
          <div className="flex flex-col md:flex-row justify-between items-start md:items-end mb-10 gap-6">
            <div>
              <h1 className="text-4xl font-bold mb-2">Recommended Destinations</h1>
              <p className="text-muted-foreground">
                {hasExactMatch 
                  ? `Found ${results.length} destinations matching your preferences.` 
                  : "No exact match found. Showing closest results."}
              </p>
            </div>
            
            <div className="flex gap-4 w-full md:w-auto">
              <button 
                onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                className="flex items-center gap-2 glass px-4 py-2 rounded-lg text-sm font-medium hover:bg-white/10 transition-colors flex-1 md:flex-none justify-center"
              >
                <SlidersHorizontal className="w-4 h-4" /> Filters
              </button>
              <button 
                onClick={() => setSortAsc(!sortAsc)}
                className="flex items-center gap-2 glass px-4 py-2 rounded-lg text-sm font-medium hover:bg-white/10 transition-colors flex-1 md:flex-none justify-center"
              >
                <ArrowUpDown className="w-4 h-4" /> Sort by Popularity
              </button>
            </div>
          </div>

          <div className="flex flex-col lg:flex-row gap-8">
            {/* Sidebar Filters */}
            <AnimatePresence>
              {(isSidebarOpen || window.innerWidth >= 1024) && (
                <motion.div 
                  initial={{ width: 0, opacity: 0 }}
                  animate={{ width: "auto", opacity: 1 }}
                  exit={{ width: 0, opacity: 0 }}
                  className="w-full lg:w-64 shrink-0"
                >
                  <div className="glass p-6 rounded-2xl sticky top-24 border border-white/5">
                    <h3 className="font-semibold text-lg mb-6 flex items-center gap-2">
                      <Search className="w-5 h-5 text-primary" /> Filter Results
                    </h3>
                    
                    <div className="space-y-6">
                      <div>
                        <h4 className="text-sm font-medium text-muted-foreground uppercase tracking-wider mb-3">Interest</h4>
                        <div className="space-y-2">
                          {["Beach", "Adventure", "Nature", "Heritage"].map(type => (
                            <label key={type} className="flex items-center gap-3 cursor-pointer group">
                              <div className={`w-5 h-5 rounded border flex items-center justify-center transition-colors ${
                                filters.interest.includes(type) ? "bg-primary border-primary" : "border-white/20 group-hover:border-white/50"
                              }`}>
                                {filters.interest.includes(type) && <div className="w-2 h-2 bg-background rounded-sm" />}
                              </div>
                              <span className="text-sm">{type}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                      
                      <div className="h-px bg-white/10" />

                      <div>
                        <h4 className="text-sm font-medium text-muted-foreground uppercase tracking-wider mb-3">Budget</h4>
                        <div className="space-y-2">
                          {["Low", "Medium", "High"].map(budget => (
                            <label key={budget} className="flex items-center gap-3 cursor-pointer group" onClick={() => toggleFilter("budget", budget)}>
                              <div className={`w-5 h-5 rounded border flex items-center justify-center transition-colors ${
                                filters.budget.includes(budget) ? "bg-primary border-primary" : "border-white/20 group-hover:border-white/50"
                              }`}>
                                {filters.budget.includes(budget) && <div className="w-2 h-2 bg-background rounded-sm" />}
                              </div>
                              <span className="text-sm">{budget}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Results Grid */}
            <div className="flex-1">
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                <AnimatePresence>
                  {displayResults.map((dest, idx) => (
                    <motion.div
                      key={dest.id}
                      layout
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      transition={{ duration: 0.3, delay: idx * 0.05 }}
                      className="group bg-card rounded-2xl overflow-hidden border border-white/5 hover:border-white/10 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl relative flex flex-col"
                    >
                      <div className="h-48 overflow-hidden relative">
                        <img 
                          src={dest.image} 
                          alt={dest.name} 
                          className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-110"
                        />
                        <div className="absolute inset-0 bg-gradient-to-t from-background via-transparent to-transparent" />
                        
                        <div className="absolute top-4 right-4 bg-background/80 backdrop-blur-md px-2 py-1 rounded-md flex items-center gap-1 text-sm font-medium border border-white/10">
                          <Star className="w-4 h-4 text-amber-400 fill-amber-400" />
                          {dest.popularity}
                        </div>
                      </div>

                      <div className="p-6 flex-1 flex flex-col">
                        <div className="flex justify-between items-start mb-2">
                          <h3 className="text-xl font-bold">{dest.name}</h3>
                        </div>
                        
                        <div className="flex flex-wrap gap-2 mb-4">
                          <span className={`text-xs px-2 py-1 rounded-md border ${getThemeClass(dest.type)}`}>
                            {dest.type}
                          </span>
                          <span className="text-xs px-2 py-1 rounded-md bg-white/5 border border-white/10 text-muted-foreground">
                            {dest.budget} Budget
                          </span>
                        </div>

                        <p className="text-sm text-muted-foreground mb-6 line-clamp-2 flex-1">
                          {dest.speciality}
                        </p>

                        <div className="mt-auto">
                          <div className="flex justify-between text-xs text-muted-foreground mb-1">
                            <span>Popularity Match</span>
                            <span>{Math.round((dest.popularity / 5) * 100)}%</span>
                          </div>
                          <div className="h-1.5 w-full bg-white/5 rounded-full overflow-hidden mb-6">
                            <div 
                              className="h-full bg-primary rounded-full" 
                              style={{ width: `${(dest.popularity / 5) * 100}%` }}
                            />
                          </div>

                          <button className="w-full py-3 rounded-xl bg-white/5 hover:bg-primary hover:text-primary-foreground font-semibold transition-all duration-300 flex justify-center items-center gap-2 group/btn border border-white/10 hover:border-primary">
                            View Details
                            <MapPin className="w-4 h-4 group-hover/btn:translate-x-1 transition-transform" />
                          </button>
                        </div>
                      </div>
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            </div>
          </div>
        </div>
      </div>
    </PageTransition>
  );
}
