<div align="center">
  <img src="https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEjRCxl7GGxflQoamqaucgrH0IikHkeGrPHycfiCBAN8lU4ES7LEPkhwMOKkctGsQvP9kZXP3J5qN-xVAItkFi0er8kuJs26gVf2kwAjKcl7EeLvBSkwXveqWpWMx_kD8lryE1hmUdyk6HWJCNo_eaJ7GjoyW6UQVEfddVUJWdbrID7p30qxB3p3B22y/s1600/Android%20Devs%20Banner%20.png" alt="Banner" width="100%" />
</div>

<h1 align="center">Hey, I'm Abhisek 👋</h1>

<h3 align="center">Full-Stack Engineer & Tech Lead at <a href="https://spacedrevision.com">SpacedRevision</a> 🚀</h3>

<p align="center">
  Building scalable EdTech products with React Native, Next.js, Spring Boot, and cloud-native infrastructure.
</p>

<p align="center">
  <a href="https://spacedrevision.com">Website</a> •
  <a href="https://linkedin.com/in/abhisekadhikari">LinkedIn</a> •
  <a href="https://twitter.com/abhisek06">X/Twitter</a> •
  <a href="https://medium.com/@abhitech">Medium</a>
</p>

---

## 🚀 About Me

Full-Stack Engineer who loves building production-grade systems across web, mobile, backend, and infrastructure. As the Tech Lead at **[SpacedRevision](https://spacedrevision.com)**, I'm developing a modern EdTech platform that combines spaced repetition, flashcards, MCQs, structured courses, and community learning — backed by analytics-driven product decisions and a financially accurate billing engine.

---

## 🧠 What I'm Building

### 📚 SpacedRevision

A full-featured learning platform helping students retain knowledge more effectively.

**Features:** Course-based learning • Flashcards with spaced repetition • MCQ practice engine • Community discussions • Subscription & course sales • Progress tracking & analytics

**Stack:** React Native + Kotlin · Next.js · Spring Boot · FastAPI · PostgreSQL · RabbitMQ · Self-hosted PostHog · Razorpay · AWS + Oracle Cloud

---

### 🎬 Video Transcoding Service

A self-hosted, GPU-accelerated video processing pipeline running on Proxmox with an NVIDIA RTX 4060 Aero.

**How it works:**

```
Raw Video → S3 Upload → S3 Event → SQS → Polling Service → Parallel Transcoding Containers
                                                                    ↓
                                                        1080p / 720p / 480p / 240p → S3
                                                                    ↓
                                                     Live Logs (Pub-Sub) → Socket Server → User
```

* Raw uploads land in S3, which pushes an event to SQS
* A polling service picks up the job and spins up transcoding containers that process resolutions in parallel
* Live transcoding logs stream via pub-sub to a WebSocket server, giving users real-time progress
* Final outputs (1080p, 720p, 480p, 240p) are offloaded back to S3

**Stack:** Proxmox · NVIDIA RTX 4060 Aero · FFmpeg · S3 · SQS · Pub-Sub · WebSockets · Docker

---

## 🏗️ Engineering Highlights

### 💳 Double-Entry Accounting Engine
Designed a robust financial system with accrual-based revenue recognition, GST compliance, deferred revenue schedules, and refund/adjustment workflows — all built on PostgreSQL with FastAPI.

### 📊 Self-Hosted Product Analytics
Deployed PostHog on Oracle Cloud for funnel analysis, retention tracking, and event-based user behavior insights across web and mobile.

### 📱 Mobile Performance
Integrated native Kotlin modules to bypass React Native bottlenecks, optimized cold start for offline-first apps, and implemented SQLite persistence with WatermelonDB.

### ☁️ Multi-Cloud Infrastructure
Running across AWS and Oracle Cloud with Docker, NGINX reverse proxying, Cloudflare R2 for asset storage, and custom server maintenance tooling.

---

## 🛠️ Tech Stack

<p align="left">
  <a href="https://kotlinlang.org" target="_blank"><img src="https://www.vectorlogo.zone/logos/kotlinlang/kotlinlang-icon.svg" alt="kotlin" width="40" height="40"/></a>
  <a href="https://www.typescriptlang.org/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/typescript/typescript-original.svg" alt="typescript" width="40" height="40"/></a>
  <a href="https://developer.android.com" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/android/android-original-wordmark.svg" alt="android" width="40" height="40"/></a>
  <a href="https://reactnative.dev/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/react/react-original-wordmark.svg" alt="react" width="40" height="40"/></a>
  <a href="https://nextjs.org/" target="_blank"><img src="https://cdn.worldvectorlogo.com/logos/nextjs-2.svg" alt="nextjs" width="40" height="40"/></a>
  <a href="https://spring.io/" target="_blank"><img src="https://www.vectorlogo.zone/logos/springio/springio-icon.svg" alt="spring" width="40" height="40"/></a>
  <a href="https://nodejs.org" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/nodejs/nodejs-original-wordmark.svg" alt="nodejs" width="40" height="40"/></a>
  <a href="https://fastapi.tiangolo.com/" target="_blank"><img src="https://cdn.worldvectorlogo.com/logos/fastapi-1.svg" alt="fastapi" width="40" height="40"/></a>
  <a href="https://www.postgresql.org/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/postgresql/postgresql-original-wordmark.svg" alt="postgresql" width="40" height="40"/></a>
  <a href="https://www.mysql.com/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/mysql/mysql-original-wordmark.svg" alt="mysql" width="40" height="40"/></a>
  <a href="https://redis.io/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/redis/redis-original-wordmark.svg" alt="redis" width="40" height="40"/></a>
  <a href="https://www.rabbitmq.com/" target="_blank"><img src="https://www.vectorlogo.zone/logos/rabbitmq/rabbitmq-icon.svg" alt="rabbitmq" width="40" height="40"/></a>
  <a href="https://www.docker.com/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/docker/docker-original-wordmark.svg" alt="docker" width="40" height="40"/></a>
  <a href="https://aws.amazon.com/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/amazonwebservices/amazonwebservices-original-wordmark.svg" alt="aws" width="40" height="40"/></a>
  <a href="https://www.nginx.com/" target="_blank"><img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/nginx/nginx-original.svg" alt="nginx" width="40" height="40"/></a>
  <a href="https://www.proxmox.com/" target="_blank"><img src="https://www.vectorlogo.zone/logos/proxmox/proxmox-icon.svg" alt="proxmox" width="40" height="40"/></a>
  <a href="https://firebase.google.com/" target="_blank"><img src="https://www.vectorlogo.zone/logos/firebase/firebase-icon.svg" alt="firebase" width="40" height="40"/></a>
  <a href="https://git-scm.com/" target="_blank"><img src="https://www.vectorlogo.zone/logos/git-scm/git-scm-icon.svg" alt="git" width="40" height="40"/></a>
  <a href="https://postman.com" target="_blank"><img src="https://www.vectorlogo.zone/logos/getpostman/getpostman-icon.svg" alt="postman" width="40" height="40"/></a>
</p>

---

## 📫 Connect With Me

<p align="left">
  <a href="https://twitter.com/abhisek06" target="blank"><img align="center" src="https://raw.githubusercontent.com/rahuldkjain/github-profile-readme-generator/master/src/images/icons/Social/twitter.svg" alt="abhisek06" height="30" width="40" /></a>
  <a href="https://linkedin.com/in/abhisekadhikari" target="blank"><img align="center" src="https://raw.githubusercontent.com/rahuldkjain/github-profile-readme-generator/master/src/images/icons/Social/linked-in-alt.svg" alt="abhisekadhikari" height="30" width="40" /></a>
  <a href="https://medium.com/@abhitech" target="blank"><img align="center" src="https://raw.githubusercontent.com/rahuldkjain/github-profile-readme-generator/master/src/images/icons/Social/medium.svg" alt="@abhitech" height="30" width="40" /></a>
</p>

📧 **abhisekadhikari@hotmail.com**
