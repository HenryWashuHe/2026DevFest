import { Sun, Moon } from "lucide-react"
import { motion } from "framer-motion"

export default function ThemeToggle({ theme, onToggle }) {
  const isLight = theme === "light"

  return (
    <button
      className="theme-toggle"
      onClick={onToggle}
      aria-label={`Switch to ${isLight ? "dark" : "light"} theme`}
      type="button"
    >
      <motion.div
        key={theme}
        initial={{ rotate: -30, opacity: 0, scale: 0.8 }}
        animate={{ rotate: 0, opacity: 1, scale: 1 }}
        transition={{ duration: 0.25 }}
        style={{ display: "flex", alignItems: "center", justifyContent: "center" }}
      >
        {isLight ? <Moon size={15} /> : <Sun size={15} />}
      </motion.div>
    </button>
  )
}
