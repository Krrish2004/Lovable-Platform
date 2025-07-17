"""
Management command to create and populate project templates.
"""

import os
import json
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.projects.models import ProjectTemplate

User = get_user_model()


class Command(BaseCommand):
    help = 'Create and populate project templates'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete existing templates before creating new ones',
        )

    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write('Deleting existing templates...')
            ProjectTemplate.objects.all().delete()

        # Get or create a system user for official templates
        system_user, created = User.objects.get_or_create(
            username='system',
            defaults={
                'email': 'system@lovable.dev',
                'is_staff': True,
                'is_superuser': False,
            }
        )

        templates_data = [
            # React + TypeScript + Vite (based on temp1)
            {
                'name': 'React TypeScript Starter',
                'description': 'Modern React app with TypeScript, Vite, Tailwind CSS, and shadcn/ui components. Perfect for building beautiful, responsive web applications.',
                'category': 'React',
                'tags': ['React', 'TypeScript', 'Vite', 'Tailwind', 'shadcn/ui', 'Components'],
                'framework': 'React',
                'language': 'typescript',
                'is_featured': True,
                'is_official': True,
                'file_structure': self.get_react_typescript_structure()
            },
            
            # Next.js App Router
            {
                'name': 'Next.js App Router',
                'description': 'Next.js 14 with App Router, TypeScript, Tailwind CSS, and modern development tools.',
                'category': 'Next.js',
                'tags': ['Next.js', 'React', 'TypeScript', 'App Router', 'Tailwind', 'SSR'],
                'framework': 'Next.js',
                'language': 'typescript',
                'is_featured': True,
                'is_official': True,
                'file_structure': self.get_nextjs_structure()
            },
            
            # Vue 3 + Composition API
            {
                'name': 'Vue 3 Composition API',
                'description': 'Vue 3 with Composition API, TypeScript, Vite, and modern Vue ecosystem tools.',
                'category': 'Vue',
                'tags': ['Vue', 'TypeScript', 'Vite', 'Composition API', 'Pinia'],
                'framework': 'Vue',
                'language': 'typescript',
                'is_featured': True,
                'is_official': True,
                'file_structure': self.get_vue3_structure()
            },
            
            # Django REST API
            {
                'name': 'Django REST API',
                'description': 'Django REST Framework with JWT authentication, PostgreSQL, and comprehensive API documentation.',
                'category': 'Backend',
                'tags': ['Django', 'REST', 'API', 'PostgreSQL', 'JWT', 'DRF'],
                'framework': 'Django',
                'language': 'python',
                'is_featured': True,
                'is_official': True,
                'file_structure': self.get_django_api_structure()
            },
            
            # Express.js + TypeScript
            {
                'name': 'Express TypeScript API',
                'description': 'Express.js API with TypeScript, MongoDB, JWT authentication, and comprehensive middleware.',
                'category': 'Backend',
                'tags': ['Express', 'Node.js', 'TypeScript', 'MongoDB', 'JWT', 'API'],
                'framework': 'Express',
                'language': 'typescript',
                'is_featured': False,
                'is_official': True,
                'file_structure': self.get_express_typescript_structure()
            },
            
            # Full Stack - MERN
            {
                'name': 'MERN Stack',
                'description': 'Full-stack application with MongoDB, Express.js, React, and Node.js. Complete authentication and CRUD operations.',
                'category': 'Full Stack',
                'tags': ['MERN', 'MongoDB', 'Express', 'React', 'Node.js', 'Full Stack'],
                'framework': 'MERN',
                'language': 'javascript',
                'is_featured': True,
                'is_official': True,
                'file_structure': self.get_mern_structure()
            },
            
            # Chrome Extension
            {
                'name': 'Chrome Extension V3',
                'description': 'Modern Chrome extension with Manifest V3, TypeScript, React for popup, and content scripts.',
                'category': 'Browser Extension',
                'tags': ['Chrome Extension', 'Manifest V3', 'TypeScript', 'React'],
                'framework': 'Chrome Extension',
                'language': 'typescript',
                'is_featured': False,
                'is_official': True,
                'file_structure': self.get_chrome_extension_structure()
            },
            
            # Mobile - React Native Expo
            {
                'name': 'React Native Expo',
                'description': 'React Native app with Expo, TypeScript, navigation, and essential mobile development tools.',
                'category': 'Mobile',
                'tags': ['React Native', 'Expo', 'TypeScript', 'Mobile', 'Navigation'],
                'framework': 'React Native',
                'language': 'typescript',
                'is_featured': False,
                'is_official': True,
                'file_structure': self.get_react_native_structure()
            }
        ]

        created_count = 0
        for template_data in templates_data:
            template, created = ProjectTemplate.objects.get_or_create(
                name=template_data['name'],
                defaults={
                    **template_data,
                    'creator': system_user
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created template: {template.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Template already exists: {template.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} new templates')
        )

    def get_react_typescript_structure(self):
        """Get file structure for React TypeScript template based on temp1"""
        return {
            "package.json": {
                "type": "file",
                "content": '''{
  "name": "react-typescript-starter",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "lint": "eslint src --ext ts,tsx --report-unused-disable-directives --max-warnings 0",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.8.1",
    "@radix-ui/react-slot": "^1.0.2",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.0.0",
    "lucide-react": "^0.263.1",
    "tailwind-merge": "^1.14.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.15",
    "@types/react-dom": "^18.2.7",
    "@typescript-eslint/eslint-plugin": "^6.0.0",
    "@typescript-eslint/parser": "^6.0.0",
    "@vitejs/plugin-react": "^4.0.3",
    "autoprefixer": "^10.4.14",
    "eslint": "^8.45.0",
    "eslint-plugin-react-hooks": "^4.6.0",
    "eslint-plugin-react-refresh": "^0.4.3",
    "postcss": "^8.4.27",
    "tailwindcss": "^3.3.3",
    "typescript": "^5.0.2",
    "vite": "^4.4.5"
  }
}''',
                "mime_type": "application/json"
            },
            "index.html": {
                "type": "file",
                "content": '''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>React TypeScript Starter</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>''',
                "mime_type": "text/html"
            },
            "src": {
                "type": "directory",
                "children": {
                    "main.tsx": {
                        "type": "file",
                        "content": '''import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)''',
                        "mime_type": "text/typescript",
                        "is_main": True
                    },
                    "App.tsx": {
                        "type": "file",
                        "content": '''import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { HomePage } from './pages/HomePage'
import { AboutPage } from './pages/AboutPage'
import { Navbar } from './components/Navbar'

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-background">
        <Navbar />
        <main className="container mx-auto px-4 py-8">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/about" element={<AboutPage />} />
          </Routes>
        </main>
      </div>
    </Router>
  )
}

export default App''',
                        "mime_type": "text/typescript"
                    },
                    "index.css": {
                        "type": "file",
                        "content": '''@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root {
    --background: 0 0% 100%;
    --foreground: 222.2 84% 4.9%;
    --card: 0 0% 100%;
    --card-foreground: 222.2 84% 4.9%;
    --popover: 0 0% 100%;
    --popover-foreground: 222.2 84% 4.9%;
    --primary: 222.2 47.4% 11.2%;
    --primary-foreground: 210 40% 98%;
    --secondary: 210 40% 96%;
    --secondary-foreground: 222.2 84% 4.9%;
    --muted: 210 40% 96%;
    --muted-foreground: 215.4 16.3% 46.9%;
    --accent: 210 40% 96%;
    --accent-foreground: 222.2 84% 4.9%;
    --destructive: 0 84.2% 60.2%;
    --destructive-foreground: 210 40% 98%;
    --border: 214.3 31.8% 91.4%;
    --input: 214.3 31.8% 91.4%;
    --ring: 222.2 84% 4.9%;
    --radius: 0.5rem;
  }

  .dark {
    --background: 222.2 84% 4.9%;
    --foreground: 210 40% 98%;
    --card: 222.2 84% 4.9%;
    --card-foreground: 210 40% 98%;
    --popover: 222.2 84% 4.9%;
    --popover-foreground: 210 40% 98%;
    --primary: 210 40% 98%;
    --primary-foreground: 222.2 47.4% 11.2%;
    --secondary: 217.2 32.6% 17.5%;
    --secondary-foreground: 210 40% 98%;
    --muted: 217.2 32.6% 17.5%;
    --muted-foreground: 215 20.2% 65.1%;
    --accent: 217.2 32.6% 17.5%;
    --accent-foreground: 210 40% 98%;
    --destructive: 0 62.8% 30.6%;
    --destructive-foreground: 210 40% 98%;
    --border: 217.2 32.6% 17.5%;
    --input: 217.2 32.6% 17.5%;
    --ring: 212.7 26.8% 83.9%;
  }
}

@layer base {
  * {
    @apply border-border;
  }
  body {
    @apply bg-background text-foreground;
  }
}''',
                        "mime_type": "text/css"
                    },
                    "components": {
                        "type": "directory",
                        "children": {
                            "Navbar.tsx": {
                                "type": "file",
                                "content": '''import { Link } from 'react-router-dom'
import { Button } from './ui/button'

export function Navbar() {
  return (
    <nav className="border-b">
      <div className="container mx-auto px-4 py-4 flex items-center justify-between">
        <Link to="/" className="text-2xl font-bold">
          App
        </Link>
        
        <div className="flex items-center space-x-4">
          <Link to="/">
            <Button variant="ghost">Home</Button>
          </Link>
          <Link to="/about">
            <Button variant="ghost">About</Button>
          </Link>
        </div>
      </div>
    </nav>
  )
}''',
                                "mime_type": "text/typescript"
                            },
                            "ui": {
                                "type": "directory",
                                "children": {
                                    "button.tsx": {
                                        "type": "file",
                                        "content": '''import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "../../lib/utils"

const buttonVariants = cva(
  "inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground hover:bg-primary/90",
        destructive: "bg-destructive text-destructive-foreground hover:bg-destructive/90",
        outline: "border border-input bg-background hover:bg-accent hover:text-accent-foreground",
        secondary: "bg-secondary text-secondary-foreground hover:bg-secondary/80",
        ghost: "hover:bg-accent hover:text-accent-foreground",
        link: "text-primary underline-offset-4 hover:underline",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-9 rounded-md px-3",
        lg: "h-11 rounded-md px-8",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button"
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }''',
                                        "mime_type": "text/typescript"
                                    }
                                }
                            }
                        }
                    },
                    "pages": {
                        "type": "directory",
                        "children": {
                            "HomePage.tsx": {
                                "type": "file",
                                "content": '''import { Button } from '../components/ui/button'

export function HomePage() {
  return (
    <div className="text-center space-y-8">
      <h1 className="text-4xl font-bold">Welcome to React TypeScript Starter</h1>
      <p className="text-xl text-muted-foreground max-w-2xl mx-auto">
        A modern React application with TypeScript, Vite, Tailwind CSS, and shadcn/ui components.
        Start building your next amazing project!
      </p>
      <div className="space-x-4">
        <Button size="lg">Get Started</Button>
        <Button variant="outline" size="lg">Learn More</Button>
      </div>
    </div>
  )
}''',
                                "mime_type": "text/typescript"
                            },
                            "AboutPage.tsx": {
                                "type": "file",
                                "content": '''export function AboutPage() {
  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <h1 className="text-3xl font-bold">About This Project</h1>
      <div className="prose prose-lg">
        <p>
          This is a modern React application built with the latest tools and best practices:
        </p>
        <ul>
          <li><strong>React 18</strong> - Latest React with concurrent features</li>
          <li><strong>TypeScript</strong> - Type safety and better developer experience</li>
          <li><strong>Vite</strong> - Fast build tool and development server</li>
          <li><strong>Tailwind CSS</strong> - Utility-first CSS framework</li>
          <li><strong>shadcn/ui</strong> - Beautiful and accessible component library</li>
          <li><strong>React Router</strong> - Client-side routing</li>
        </ul>
        <p>
          Perfect for building modern web applications with a great developer experience.
        </p>
      </div>
    </div>
  )
}''',
                                "mime_type": "text/typescript"
                            }
                        }
                    },
                    "lib": {
                        "type": "directory",
                        "children": {
                            "utils.ts": {
                                "type": "file",
                                "content": '''import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}''',
                                "mime_type": "text/typescript"
                            }
                        }
                    }
                }
            },
            "tailwind.config.js": {
                "type": "file",
                "content": '''/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    './pages/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './app/**/*.{ts,tsx}',
    './src/**/*.{ts,tsx}',
  ],
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      colors: {
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
    },
  },
  plugins: [],
}''',
                "mime_type": "application/javascript"
            },
            "vite.config.ts": {
                "type": "file",
                "content": '''import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
})''',
                "mime_type": "text/typescript"
            },
            "tsconfig.json": {
                "type": "file",
                "content": '''{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}''',
                "mime_type": "application/json"
            },
            "README.md": {
                "type": "file",
                "content": '''# React TypeScript Starter

A modern React application with TypeScript, Vite, Tailwind CSS, and shadcn/ui components.

## Features

- ⚡️ **Vite** - Fast build tool and development server
- ⚛️ **React 18** - Latest React with concurrent features
- 🎯 **TypeScript** - Type safety and better developer experience
- 🎨 **Tailwind CSS** - Utility-first CSS framework
- 🧩 **shadcn/ui** - Beautiful and accessible component library
- 🚀 **React Router** - Client-side routing

## Getting Started

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm run dev
```

3. Open [http://localhost:5173](http://localhost:5173) in your browser.

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

## Project Structure

```
src/
├── components/          # Reusable UI components
│   └── ui/             # shadcn/ui components
├── pages/              # Page components
├── lib/                # Utility functions
├── App.tsx             # Main app component
├── main.tsx           # Application entry point
└── index.css          # Global styles
```

## Learn More

- [React Documentation](https://reactjs.org/)
- [TypeScript Documentation](https://www.typescriptlang.org/)
- [Vite Documentation](https://vitejs.dev/)
- [Tailwind CSS Documentation](https://tailwindcss.com/)
- [shadcn/ui Documentation](https://ui.shadcn.com/)
''',
                "mime_type": "text/markdown"
            }
        }

    def get_nextjs_structure(self):
        """Get file structure for Next.js App Router template"""
        return {
            "package.json": {
                "type": "file",
                "content": '''{
  "name": "nextjs-app-router",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint"
  },
  "dependencies": {
    "next": "14.0.4",
    "react": "^18",
    "react-dom": "^18",
    "@next/font": "14.0.4"
  },
  "devDependencies": {
    "typescript": "^5",
    "@types/node": "^20",
    "@types/react": "^18",
    "@types/react-dom": "^18",
    "autoprefixer": "^10.0.1",
    "postcss": "^8",
    "tailwindcss": "^3.3.0",
    "eslint": "^8",
    "eslint-config-next": "14.0.4"
  }
}''',
                "mime_type": "application/json"
            },
            "app": {
                "type": "directory",
                "children": {
                    "layout.tsx": {
                        "type": "file",
                        "content": '''import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'Next.js App Router',
  description: 'Modern Next.js app with App Router',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>{children}</body>
    </html>
  )
}''',
                        "mime_type": "text/typescript",
                        "is_main": True
                    },
                    "page.tsx": {
                        "type": "file",
                        "content": '''export default function Home() {
  return (
    <main className="min-h-screen p-24">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-4xl font-bold mb-8">Next.js App Router</h1>
        <p className="text-lg text-gray-600">
          Welcome to your Next.js application with App Router, TypeScript, and Tailwind CSS.
        </p>
      </div>
    </main>
  )
}''',
                        "mime_type": "text/typescript"
                    },
                    "globals.css": {
                        "type": "file",
                        "content": '''@tailwind base;
@tailwind components;
@tailwind utilities;''',
                        "mime_type": "text/css"
                    }
                }
            },
            "next.config.js": {
                "type": "file",
                "content": '''/** @type {import('next').NextConfig} */
const nextConfig = {}

module.exports = nextConfig''',
                "mime_type": "application/javascript"
            }
        }

    def get_vue3_structure(self):
        """Get file structure for Vue 3 template"""
        return {
            "package.json": {
                "type": "file",
                "content": '''{
  "name": "vue3-composition-api",
  "version": "0.0.0",
  "private": true,
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.3.4",
    "vue-router": "^4.2.4",
    "pinia": "^2.1.6"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^4.2.3",
    "typescript": "^5.0.2",
    "vue-tsc": "^1.8.5",
    "vite": "^4.4.5"
  }
}''',
                "mime_type": "application/json"
            },
            "src": {
                "type": "directory",
                "children": {
                    "main.ts": {
                        "type": "file",
                        "content": '''import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')''',
                        "mime_type": "text/typescript",
                        "is_main": True
                    },
                    "App.vue": {
                        "type": "file",
                        "content": '''<template>
  <div id="app">
    <nav>
      <router-link to="/">Home</router-link>
      <router-link to="/about">About</router-link>
    </nav>
    <router-view />
  </div>
</template>

<script setup lang="ts">
// This starter template is using Vue 3 <script setup> SFCs
</script>

<style>
#app {
  font-family: Avenir, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-align: center;
  color: #2c3e50;
  margin-top: 60px;
}
</style>''',
                        "mime_type": "text/x-vue"
                    }
                }
            }
        }

    def get_django_api_structure(self):
        """Get file structure for Django REST API template"""
        return {
            "requirements.txt": {
                "type": "file",
                "content": '''Django==4.2.10
djangorestframework==3.14.0
django-cors-headers==4.3.1
python-decouple==3.8
psycopg2-binary==2.9.9
djangorestframework-simplejwt==5.3.0
django-filter==23.5
celery==5.3.4
redis==5.0.1''',
                "mime_type": "text/plain"
            },
            "manage.py": {
                "type": "file",
                "content": '''#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

if __name__ == '__main__':
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)''',
                "mime_type": "text/x-python",
                "is_main": True
            },
            "config": {
                "type": "directory",
                "children": {
                    "settings.py": {
                        "type": "file",
                        "content": '''from pathlib import Path
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='your-secret-key')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1').split(',')

DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'django_filters',
]

LOCAL_APPS = [
    'apps.authentication',
    'apps.api',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
    ],
}

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='django_api'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default='password'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}''',
                        "mime_type": "text/x-python"
                    }
                }
            }
        }

    def get_express_typescript_structure(self):
        """Get file structure for Express TypeScript API"""
        return {
            "package.json": {
                "type": "file",
                "content": '''{
  "name": "express-typescript-api",
  "version": "1.0.0",
  "description": "Express.js API with TypeScript",
  "main": "dist/server.js",
  "scripts": {
    "dev": "nodemon src/server.ts",
    "build": "tsc",
    "start": "node dist/server.js"
  },
  "dependencies": {
    "express": "^4.18.2",
    "mongoose": "^7.5.0",
    "jsonwebtoken": "^9.0.2",
    "bcryptjs": "^2.4.3",
    "cors": "^2.8.5",
    "helmet": "^7.0.0",
    "dotenv": "^16.3.1"
  },
  "devDependencies": {
    "@types/express": "^4.17.17",
    "@types/node": "^20.5.0",
    "@types/jsonwebtoken": "^9.0.2",
    "@types/bcryptjs": "^2.4.2",
    "@types/cors": "^2.8.13",
    "typescript": "^5.1.6",
    "nodemon": "^3.0.1",
    "ts-node": "^10.9.1"
  }
}''',
                "mime_type": "application/json"
            },
            "src": {
                "type": "directory",
                "children": {
                    "server.ts": {
                        "type": "file",
                        "content": '''import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import dotenv from 'dotenv';
import mongoose from 'mongoose';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json());

// Routes
app.get('/', (req, res) => {
  res.json({ message: 'Express TypeScript API is running!' });
});

// Connect to MongoDB
mongoose.connect(process.env.MONGODB_URI || 'mongodb://localhost:27017/express-api')
  .then(() => console.log('Connected to MongoDB'))
  .catch((error) => console.error('MongoDB connection error:', error));

app.listen(PORT, () => {
  console.log(`Server is running on port ${PORT}`);
});''',
                        "mime_type": "text/typescript",
                        "is_main": True
                    }
                }
            }
        }

    def get_mern_structure(self):
        """Get file structure for MERN stack template"""
        return {
            "package.json": {
                "type": "file",
                "content": '''{
  "name": "mern-stack-app",
  "version": "1.0.0",
  "description": "Full-stack MERN application",
  "main": "server.js",
  "scripts": {
    "dev": "concurrently \"npm run server\" \"npm run client\"",
    "server": "nodemon server.js",
    "client": "npm start --prefix client",
    "heroku-postbuild": "NPM_CONFIG_PRODUCTION=false npm install --prefix client && npm run build --prefix client"
  },
  "dependencies": {
    "express": "^4.18.2",
    "mongoose": "^7.5.0",
    "jsonwebtoken": "^9.0.2",
    "bcryptjs": "^2.4.3"
  },
  "devDependencies": {
    "nodemon": "^3.0.1",
    "concurrently": "^8.2.0"
  }
}''',
                "mime_type": "application/json"
            },
            "server.js": {
                "type": "file",
                "content": '''const express = require('express');
const mongoose = require('mongoose');
const path = require('path');

const app = express();

// Middleware
app.use(express.json());

// Connect to MongoDB
mongoose.connect(process.env.MONGODB_URI || 'mongodb://localhost:27017/mern-app', {
  useNewUrlParser: true,
  useUnifiedTopology: true,
});

// Routes
app.get('/api/test', (req, res) => {
  res.json({ message: 'MERN Stack API is working!' });
});

// Serve static assets in production
if (process.env.NODE_ENV === 'production') {
  app.use(express.static(path.join(__dirname, 'client/build')));
  
  app.get('*', (req, res) => {
    res.sendFile(path.join(__dirname, 'client/build', 'index.html'));
  });
}

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => console.log(`Server running on port ${PORT}`));''',
                "mime_type": "application/javascript",
                "is_main": True
            }
        }

    def get_chrome_extension_structure(self):
        """Get file structure for Chrome Extension template"""
        return {
            "manifest.json": {
                "type": "file",
                "content": '''{
  "manifest_version": 3,
  "name": "Chrome Extension V3",
  "version": "1.0.0",
  "description": "Modern Chrome extension with Manifest V3",
  "permissions": ["storage", "activeTab"],
  "action": {
    "default_popup": "popup.html",
    "default_title": "Chrome Extension"
  },
  "content_scripts": [
    {
      "matches": ["<all_urls>"],
      "js": ["content.js"]
    }
  ],
  "background": {
    "service_worker": "background.js"
  }
}''',
                "mime_type": "application/json",
                "is_main": True
            },
            "popup.html": {
                "type": "file",
                "content": '''<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {
      width: 300px;
      padding: 20px;
    }
    .container {
      text-align: center;
    }
    button {
      background: #4285f4;
      color: white;
      border: none;
      padding: 10px 20px;
      border-radius: 4px;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="container">
    <h2>Chrome Extension</h2>
    <p>Your extension is working!</p>
    <button id="action-btn">Click Me</button>
  </div>
  <script src="popup.js"></script>
</body>
</html>''',
                "mime_type": "text/html"
            }
        }

    def get_react_native_structure(self):
        """Get file structure for React Native Expo template"""
        return {
            "package.json": {
                "type": "file",
                "content": '''{
  "name": "react-native-expo-app",
  "version": "1.0.0",
  "main": "node_modules/expo/AppEntry.js",
  "scripts": {
    "start": "expo start",
    "android": "expo start --android",
    "ios": "expo start --ios",
    "web": "expo start --web"
  },
  "dependencies": {
    "expo": "~49.0.0",
    "react": "18.2.0",
    "react-native": "0.72.6",
    "@expo/vector-icons": "^13.0.0",
    "@react-navigation/native": "^6.0.2",
    "@react-navigation/stack": "^6.0.3"
  },
  "devDependencies": {
    "@babel/core": "^7.20.0",
    "@types/react": "~18.2.14",
    "typescript": "^5.1.3"
  }
}''',
                "mime_type": "application/json"
            },
            "App.tsx": {
                "type": "file",
                "content": '''import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

export default function App() {
  return (
    <View style={styles.container}>
      <Text style={styles.title}>React Native Expo App</Text>
      <Text style={styles.subtitle}>Your mobile app is ready!</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 10,
  },
  subtitle: {
    fontSize: 16,
    color: '#666',
  },
});''',
                "mime_type": "text/typescript",
                "is_main": True
            }
        } 