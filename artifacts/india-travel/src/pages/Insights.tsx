import { motion } from "framer-motion";
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, ScatterChart, Scatter, ZAxis
} from "recharts";
import { PageTransition } from "../components/layout/PageTransition";
import { destinations } from "../data/destinations";

export function Insights() {
  // 1. Destination Type Distribution
  const typeData = [
    { name: "Beach", value: destinations.filter(d => d.type === "Beach").length },
    { name: "Adventure", value: destinations.filter(d => d.type === "Adventure").length },
    { name: "Heritage", value: destinations.filter(d => d.type === "Heritage").length },
    { name: "Nature", value: destinations.filter(d => d.type === "Nature").length },
  ];

  // 2. Best Time to Visit (Season count)
  const seasonCounts: Record<string, number> = {};
  destinations.forEach(d => {
    d.season.forEach(s => {
      seasonCounts[s] = (seasonCounts[s] || 0) + 1;
    });
  });
  const seasonData = Object.entries(seasonCounts).map(([name, value]) => ({ name, value }));

  // 3. Popularity Distribution (Rounding to nearest 0.5)
  const popData = destinations.map(d => ({
    name: d.name,
    popularity: d.popularity
  })).sort((a, b) => b.popularity - a.popularity);

  // 4. Interest vs Budget Matrix (Scatter for Heatmap feel)
  const matrixData: any[] = [];
  const budgets = ["Low", "Medium", "High"];
  const interests = ["Beach", "Adventure", "Heritage", "Nature"];
  
  interests.forEach((interest, iIdx) => {
    budgets.forEach((budget, bIdx) => {
      const count = destinations.filter(d => d.type === interest && d.budget === budget).length;
      if (count > 0) {
        matrixData.push({ x: bIdx, y: iIdx, z: count * 100, name: `${interest} - ${budget}`, count });
      }
    });
  });

  const COLORS = ['#0EA5E9', '#15803D', '#D97706', '#16A34A'];
  const PIE_COLORS = ['#F59E0B', '#3B82F6', '#8B5CF6', '#10B981'];

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-card/90 backdrop-blur-sm border border-white/10 p-3 rounded-lg shadow-xl">
          <p className="text-foreground font-medium">{label || payload[0].payload.name}</p>
          <p className="text-primary">{payload[0].value} Destinations</p>
        </div>
      );
    }
    return null;
  };

  return (
    <PageTransition>
      <div className="pt-24 pb-20 min-h-screen bg-background">
        <div className="container mx-auto px-6 md:px-12">
          <div className="mb-12">
            <h1 className="text-4xl font-bold mb-4">Travel Insights Dashboard</h1>
            <div className="w-20 h-1 bg-primary rounded-full mb-4" />
            <p className="text-muted-foreground text-lg">
              Data-driven analysis of Indian travel destinations.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            
            {/* Chart 1: Type Distribution */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass p-6 rounded-3xl border border-white/5"
            >
              <h3 className="text-xl font-semibold mb-6">Destination Types</h3>
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={typeData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                    <XAxis dataKey="name" stroke="#94A3B8" tick={{fill: '#94A3B8'}} />
                    <YAxis stroke="#94A3B8" tick={{fill: '#94A3B8'}} allowDecimals={false} />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                      {typeData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </motion.div>

            {/* Chart 2: Season Pie Chart */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="glass p-6 rounded-3xl border border-white/5"
            >
              <h3 className="text-xl font-semibold mb-6">Best Time to Visit</h3>
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={seasonData}
                      cx="50%"
                      cy="50%"
                      innerRadius={80}
                      outerRadius={110}
                      paddingAngle={5}
                      dataKey="value"
                      stroke="none"
                    >
                      {seasonData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip content={<CustomTooltip />} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex justify-center gap-4 mt-4">
                {seasonData.map((entry, index) => (
                  <div key={entry.name} className="flex items-center gap-2 text-sm text-muted-foreground">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: PIE_COLORS[index % PIE_COLORS.length] }} />
                    {entry.name}
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Chart 3: Popularity Bar Chart */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="glass p-6 rounded-3xl border border-white/5 lg:col-span-2"
            >
              <h3 className="text-xl font-semibold mb-6">Popularity Rankings</h3>
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={popData} margin={{ top: 20, right: 30, left: 0, bottom: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                    <XAxis 
                      dataKey="name" 
                      stroke="#94A3B8" 
                      tick={{fill: '#94A3B8', fontSize: 12}} 
                      angle={-45}
                      textAnchor="end"
                      height={60}
                    />
                    <YAxis stroke="#94A3B8" tick={{fill: '#94A3B8'}} domain={[4, 5]} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#1E293B', borderColor: '#334155', borderRadius: '8px' }}
                      itemStyle={{ color: '#F59E0B' }}
                    />
                    <Bar dataKey="popularity" fill="#F59E0B" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </motion.div>

          </div>
        </div>
      </div>
    </PageTransition>
  );
}
