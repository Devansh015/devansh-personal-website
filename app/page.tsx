"use client"

import { useState, useEffect } from "react"
import { ArrowDownRight } from "lucide-react"
import Link from "next/link"
import Image from "next/image"
import TypewriterName from "./TypewriterName"
import Interstellar from "./Interstellar"
import { useTheme } from "./ThemeProvider"

export default function Portfolio() {
  const { theme, toggleTheme } = useTheme()
  const [views, setViews] = useState<number | null>(null)
  const [showViewIncrement, setShowViewIncrement] = useState(false)
  const [animateViewIncrement, setAnimateViewIncrement] = useState(false)
  const aboutLines = [
    "Fourth-year Computer Science student at Wilfrid Laurier University.",
    "Currently a Research Assistant at the University of California Merced.",
    "Interested in full-stack engineering, and AI/ML development",
    "In my freetime I enjoy the gym, basketball, watching new movies, and trying new food spots."
  ]

  useEffect(() => {
    let animationFrame: number | null = null
    let countTimeout: ReturnType<typeof setTimeout> | null = null
    let fadeTimeout: ReturnType<typeof setTimeout> | null = null
    let hideTimeout: ReturnType<typeof setTimeout> | null = null
    let isMounted = true

    fetch("/api/views", { method: "POST" })
      .then((res) => res.json())
      .then((data) => {
        const nextViews = Number(data.views)

        if (!isMounted || !Number.isFinite(nextViews)) {
          return
        }

        setViews(Math.max(nextViews - 1, 0))
        setShowViewIncrement(true)
        animationFrame = window.requestAnimationFrame(() => {
          if (isMounted) {
            setAnimateViewIncrement(true)
          }
        })

        countTimeout = setTimeout(() => {
          if (isMounted) {
            setViews(nextViews)
          }
        }, 850)

        fadeTimeout = setTimeout(() => {
          if (isMounted) {
            setAnimateViewIncrement(false)
          }
        }, 1200)

        hideTimeout = setTimeout(() => {
          if (isMounted) {
            setShowViewIncrement(false)
          }
        }, 3400)
      })
      .catch(() => {})

    return () => {
      isMounted = false

      if (animationFrame !== null) {
        window.cancelAnimationFrame(animationFrame)
      }

      if (countTimeout) {
        clearTimeout(countTimeout)
      }

      if (fadeTimeout) {
        clearTimeout(fadeTimeout)
      }

      if (hideTimeout) {
        clearTimeout(hideTimeout)
      }
    }
  }, [])

  return (
    <div
      className={`min-h-screen transition-colors duration-300 font-sans ${
        theme === "dark" ? "dark-starfield bg-black text-[#d4d4d4]" : "bg-white text-gray-900"
      }`}
    >
      <div className="max-w-[600px] mx-auto px-5 py-6">
        {/* Header */}
        <header className={`flex justify-between items-center mb-8 pb-4 border-b ${theme === "dark" ? "border-gray-800" : "border-gray-200"}`}>
          <div className={`flex min-h-6 min-w-[88px] items-center gap-1.5 text-sm font-medium ${theme === "dark" ? "text-gray-400" : "text-gray-500"}`}>
            {views !== null && (
              <>
                <span>{views.toLocaleString()} views</span>
                {showViewIncrement && (
                  <span
                    className={`text-[11px] font-normal tracking-normal transition-opacity duration-[2200ms] ease-out ${
                      theme === "dark" ? "text-gray-500" : "text-gray-400"
                    } ${
                      animateViewIncrement ? "opacity-100" : "opacity-0"
                    }`}
                  >
                    +1
                  </span>
                )}
              </>
            )}
          </div>
          <nav className="flex items-center gap-4 text-sm">
            <Link href="https://github.com/Devansh015?tab=repositories" className="hover:underline">projects</Link>
            <Link href="https://letterboxd.com/Devansh015/" className="hover:underline">letterboxd</Link>
            <Link href="/Devansh_JainResume.pdf" className="hover:underline">resume</Link>
            <button onClick={toggleTheme} className="hover:opacity-70 transition-opacity" aria-label="Toggle theme">
              {theme === "dark" ? "☀️" : "🌙"}
            </button>
          </nav>
        </header>

        {/* Introduction */}
        <section className="mb-8">
          <h2 className={`text-2xl font-bold mb-2 ${theme === "dark" ? "text-white" : "text-gray-900"}`}>
            Hi, I&apos;m <TypewriterName/><Interstellar />
          </h2>
          <div className="mb-4 py-1">
            <h3 className="mb-4 text-[13px] font-semibold uppercase tracking-[0.14em] text-gray-500">
              About Me
            </h3>
            <ul className={`max-w-[560px] space-y-2 text-[15px] leading-7 ${theme === "dark" ? "text-white" : "text-gray-700"}`}>
              {aboutLines.map((line) => (
                <li key={line} className="flex items-start gap-1.5">
                  <ArrowDownRight aria-hidden="true" className="mt-[7px] h-3.5 w-3.5 shrink-0 text-gray-500" strokeWidth={2} />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Experience */}
        <section className="mb-8">
          <h3 className={`text-sm font-semibold uppercase tracking-wide mb-3 ${theme === "dark" ? "text-gray-500" : "text-black"}`}>
            Experience
          </h3>
          <div className="space-y-3">
            {[
              { company: "TD Bank", role: "DevOps Engineer Intern", date: "Sep 2026 – Dec 2026", img: "/td-bank-logo.png" },
              { company: "University of California Merced", role: "Research Assistant", date: "May 2026 – Aug 2026", img: "/UC_Merced_Seal.png" },
              { company: "Jain Consultants", role: "Software Engineering Intern", date: "May 2025 – Aug 2025", img: "/image1.png" },
              { company: "OneDrug", role: "Software Engineering Intern", date: "May 2024 – Aug 2024", img: "/OneDrug-Photoroom.png" },
              { company: "Accumine Technologies", role: "Software Engineering Intern", date: "Jun 2023 – Aug 2023", img: "/accuminetech-Photoroom.png" },
            ].map((exp) => (
              <div key={exp.company} className={`flex items-center gap-3 p-3 rounded-lg transition-colors ${theme === "dark" ? "hover:bg-gray-900/50" : "hover:bg-gray-50"}`}>
                <div className={`flex-shrink-0 w-10 h-10 rounded-lg bg-white border flex items-center justify-center overflow-hidden ${theme === "dark" ? "border-gray-700" : "border-gray-200"}`}>
                  <Image src={exp.img} alt={exp.company} width={32} height={32} className="object-contain" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <p className={`font-medium text-sm truncate ${theme === "dark" ? "text-white" : "text-gray-900"}`}>{exp.company}</p>
                    <span className={`ml-auto text-right text-xs tabular-nums whitespace-nowrap flex-shrink-0 ${theme === "dark" ? "text-white" : "text-black"}`}>{exp.date}</span>
                  </div>
                  <p className={`text-xs ${theme === "dark" ? "text-gray-400" : "text-gray-500"}`}>{exp.role}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Connect */}
        <section className="mb-6 flex items-start justify-between gap-6">
          <div className="min-w-0">
            <h3 className={`text-sm font-semibold uppercase tracking-wide mb-3 ${theme === "dark" ? "text-gray-500" : "text-black"}`}>
              Connect
            </h3>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
              <Link href="mailto:devansh_jain@outlook.com" className="hover:underline">email</Link>
              <Link href="https://github.com/Devansh015" className="hover:underline">github</Link>
              <Link href="https://linkedin.com/in/devanshj15" className="hover:underline">linkedin</Link>
              <Link href="https://x.com/__devanshjain" className="hover:underline">twitter</Link>
            </div>
          </div>

          {/* CS Webring */}
          <div className="flex shrink-0 items-center gap-2 pt-7" aria-label="CS Webring">
            <a href="https://wluring.com/go?site=https%3A%2F%2Fdevanshjain.me%2F&nav=prev">&#8592;</a>
            <a href="https://wluring.com/">
              <img
                src={theme === "dark" ? "https://wluring.com/icon.white.svg" : "https://wluring.com/icon.black.svg"}
                alt="CS Webring"
                style={{ width: 24, height: "auto", opacity: 0.8 }}
              />
            </a>
            <a href="https://wluring.com/go?site=https%3A%2F%2Fdevanshjain.me%2F&nav=next">&#8594;</a>
          </div>
        </section>

        {/* Footer */}
        <footer className={`pt-4 border-t text-xs ${theme === "dark" ? "border-gray-800 text-gray-500" : "border-gray-200 text-gray-400"}`}>
          <span>© 2026 Devansh Jain</span>
        </footer>
      </div>
    </div>
  )
}
