import { motion } from "framer-motion";
import { Plane } from "lucide-react";
import { useEffect, useState } from "react";

export function Loader() {
  const [mounted, setMounted] = useState(false);
  
  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) return null;

  return (
    <motion.div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-background"
      initial={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.5 }}
    >
      <motion.div
        animate={{ 
          x: [-100, 100], 
          y: [0, -20, 0],
          opacity: [0, 1, 0] 
        }}
        transition={{ 
          duration: 1.5, 
          repeat: Infinity,
          ease: "easeInOut" 
        }}
        className="flex items-center gap-4"
      >
        <Plane className="w-12 h-12 text-primary" />
        <span className="text-2xl font-bold tracking-widest text-primary uppercase">INDIA AI</span>
      </motion.div>
    </motion.div>
  );
}
