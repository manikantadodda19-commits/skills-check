"""
Skills Database — Maps job roles to required skills, ATS keywords, industry benchmarks,
skill aliases, and learning resources.
"""

JOB_ROLES = {
    "AI / ML Engineer": {
        "technical_skills": [
            "Python", "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
            "Keras", "Scikit-Learn", "NLP", "Computer Vision", "Neural Networks",
            "Data Preprocessing", "Feature Engineering", "Model Deployment",
            "MLOps", "NumPy", "Pandas", "Matplotlib", "SQL", "Git",
            "Docker", "AWS", "REST API", "Flask", "FastAPI", "Linux",
            "Statistics", "Probability", "Linear Algebra", "Calculus"
        ],
        "soft_skills": [
            "Problem Solving", "Communication", "Teamwork", "Critical Thinking",
            "Research", "Presentation", "Time Management", "Analytical Thinking"
        ],
        "ats_keywords": [
            "Python", "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
            "NLP", "Computer Vision", "Neural Networks", "AWS", "Docker",
            "REST API", "SQL", "Scikit-Learn", "Pandas", "NumPy",
            "Model Deployment", "MLOps", "Data Pipeline", "Feature Engineering",
            "Keras", "Flask", "FastAPI", "Git", "Linux", "Statistics"
        ],
        "industry_avg": {
            "technical": 78,
            "soft": 72,
            "projects": 75
        },
        "description": "Develop machine learning models, analyze data, and deploy AI solutions into production.",
        "sample_jobs": [
            {
                "title": "AI / ML Engineer",
                "company": "Example Big Tech (Sample Profile)",
                "location": "New York, NY / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "AI ML Engineer jobs"
            },
            {
                "title": "Applied Machine Learning Engineer",
                "company": "Example Cloud Platform (Sample Profile)",
                "location": "Seattle, WA / Remote",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Applied Machine Learning Engineer jobs"
            },
            {
                "title": "Junior ML / NLP Engineer",
                "company": "Example AI Startup (Sample Profile)",
                "location": "San Francisco, CA / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Junior Machine Learning NLP Engineer jobs"
            }
        ]
    },

    "Data Scientist": {
        "technical_skills": [
            "Python", "R", "SQL", "Machine Learning", "Deep Learning",
            "Statistics", "Probability", "Data Visualization", "Tableau", "Power BI",
            "Pandas", "NumPy", "Scikit-Learn", "TensorFlow", "PyTorch",
            "NLP", "A/B Testing", "Hypothesis Testing", "Regression",
            "Classification", "Clustering", "Feature Engineering",
            "Big Data", "Spark", "Hadoop", "Excel", "Git", "Jupyter"
        ],
        "soft_skills": [
            "Communication", "Storytelling", "Problem Solving", "Analytical Thinking",
            "Business Acumen", "Presentation", "Teamwork", "Curiosity"
        ],
        "ats_keywords": [
            "Python", "R", "SQL", "Machine Learning", "Statistics",
            "Data Visualization", "Tableau", "Power BI", "Pandas", "NumPy",
            "Scikit-Learn", "TensorFlow", "NLP", "A/B Testing", "Regression",
            "Classification", "Big Data", "Spark", "Feature Engineering",
            "Hypothesis Testing", "Deep Learning", "Jupyter", "Git"
        ],
        "industry_avg": {
            "technical": 76,
            "soft": 70,
            "projects": 73
        },
        "description": "Analyze complex datasets to derive insights, design experiments, and build predictive models.",
        "sample_jobs": [
            {
                "title": "Data Scientist, Product Analytics",
                "company": "Example Consumer Tech (Sample Profile)",
                "location": "Menlo Park, CA / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Data Scientist Product Analytics jobs"
            },
            {
                "title": "Senior Data Scientist",
                "company": "Example Streaming Platform (Sample Profile)",
                "location": "Remote",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Senior Data Scientist remote jobs"
            },
            {
                "title": "Associate Data Scientist",
                "company": "Example Enterprise SaaS (Sample Profile)",
                "location": "Redmond, WA / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Associate Data Scientist jobs"
            }
        ]
    },

    "Software Engineer": {
        "technical_skills": [
            "Python", "Java", "JavaScript", "TypeScript", "C++", "C#",
            "HTML", "CSS", "React", "Angular", "Node.js", "Express.js",
            "SQL", "NoSQL", "MongoDB", "PostgreSQL", "MySQL",
            "REST API", "GraphQL", "Docker", "Kubernetes", "AWS", "Azure", "GCP",
            "Git", "CI/CD", "Agile", "Scrum", "Linux",
            "Data Structures", "Algorithms", "System Design", "OOP",
            "Microservices", "Testing", "Unit Testing"
        ],
        "soft_skills": [
            "Communication", "Teamwork", "Problem Solving", "Time Management",
            "Leadership", "Adaptability", "Code Review", "Mentoring"
        ],
        "ats_keywords": [
            "Python", "Java", "JavaScript", "React", "Node.js", "SQL",
            "REST API", "Docker", "Kubernetes", "AWS", "Git", "CI/CD",
            "Agile", "Microservices", "System Design", "OOP",
            "Data Structures", "Algorithms", "TypeScript", "MongoDB",
            "PostgreSQL", "GraphQL", "Linux", "Testing", "HTML", "CSS"
        ],
        "industry_avg": {
            "technical": 80,
            "soft": 74,
            "projects": 78
        },
        "description": "Design, develop, test, and maintain scalable software applications and distributed systems.",
        "sample_jobs": [
            {
                "title": "Software Engineer (Full Stack)",
                "company": "Example Tech Company (Sample Profile)",
                "location": "Mountain View, CA / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Full Stack Software Engineer jobs"
            },
            {
                "title": "Backend Software Engineer",
                "company": "Example FinTech (Sample Profile)",
                "location": "New York, NY / Remote",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Backend Software Engineer jobs"
            },
            {
                "title": "Junior Software Developer",
                "company": "Example SaaS Platform (Sample Profile)",
                "location": "Austin, TX / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Junior Software Developer jobs"
            }
        ]
    },

    "Cloud Engineer": {
        "technical_skills": [
            "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform",
            "Ansible", "Jenkins", "CI/CD", "Linux", "Bash", "Python",
            "Networking", "TCP/IP", "DNS", "Load Balancing", "VPN",
            "IAM", "Security", "Monitoring", "CloudWatch", "Prometheus",
            "Grafana", "Serverless", "Lambda", "EC2", "S3", "RDS",
            "VPC", "CloudFormation", "Helm", "Git", "SQL"
        ],
        "soft_skills": [
            "Problem Solving", "Communication", "Teamwork", "Documentation",
            "Troubleshooting", "Critical Thinking", "Adaptability", "Time Management"
        ],
        "ats_keywords": [
            "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform",
            "CI/CD", "Linux", "Python", "Serverless", "Lambda",
            "EC2", "S3", "IAM", "VPC", "CloudFormation", "Jenkins",
            "Monitoring", "Networking", "Bash", "Ansible", "Helm",
            "Security", "Load Balancing", "Git", "SQL"
        ],
        "industry_avg": {
            "technical": 75,
            "soft": 70,
            "projects": 72
        },
        "description": "Architect, automate, deploy, and operate reliable cloud infrastructure and DevOps pipelines.",
        "sample_jobs": [
            {
                "title": "Cloud Infrastructure Engineer",
                "company": "Example Cloud Provider (Sample Profile)",
                "location": "Seattle, WA / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Cloud Infrastructure Engineer jobs"
            },
            {
                "title": "DevOps / Cloud Engineer",
                "company": "Example Enterprise Tech (Sample Profile)",
                "location": "Remote",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "DevOps Cloud Engineer remote jobs"
            },
            {
                "title": "Site Reliability Engineer",
                "company": "Example Platform Co. (Sample Profile)",
                "location": "Austin, TX / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Site Reliability Engineer jobs"
            }
        ]
    },

    "Data Analyst": {
        "technical_skills": [
            "SQL", "Excel", "Python", "R", "Tableau", "Power BI",
            "Data Visualization", "Statistics", "Data Cleaning",
            "Pandas", "NumPy", "Google Analytics", "Looker",
            "A/B Testing", "Hypothesis Testing", "Regression",
            "ETL", "Data Warehousing", "BigQuery", "Redshift",
            "Reporting", "Dashboard", "VBA", "Google Sheets", "Git"
        ],
        "soft_skills": [
            "Communication", "Analytical Thinking", "Attention to Detail",
            "Problem Solving", "Presentation", "Storytelling",
            "Business Acumen", "Time Management"
        ],
        "ats_keywords": [
            "SQL", "Excel", "Python", "Tableau", "Power BI",
            "Data Visualization", "Statistics", "Pandas", "NumPy",
            "A/B Testing", "ETL", "Data Warehousing", "BigQuery",
            "Google Analytics", "Looker", "Reporting", "Dashboard",
            "Regression", "Data Cleaning", "R", "Git"
        ],
        "industry_avg": {
            "technical": 74,
            "soft": 72,
            "projects": 70
        },
        "description": "Collect, clean, and analyze datasets to build dashboards and guide data-driven business decisions.",
        "sample_jobs": [
            {
                "title": "Data Analyst",
                "company": "Example Marketplace (Sample Profile)",
                "location": "San Francisco, CA / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Data Analyst jobs"
            },
            {
                "title": "Business Intelligence Analyst",
                "company": "Example E-Commerce (Sample Profile)",
                "location": "Remote",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Business Intelligence Analyst remote jobs"
            },
            {
                "title": "Product Data Analyst",
                "company": "Example FinTech (Sample Profile)",
                "location": "New York, NY / Hybrid",
                "type": "Full Time · Sample Role",
                "is_sample": True,
                "search_query": "Product Data Analyst jobs"
            }
        ]
    }
}

# Additional cross-role technical skills recognized during general NLP / JD analysis
EXTRA_TECHNICAL_SKILLS = [
    "Django", "Next.js", "Vue.js", "Tailwind CSS", "Redis", "Kafka",
    "RabbitMQ", "Snowflake", "dbt", "Airflow", "Spark", "PySpark",
    "LangChain", "Hugging Face", "LLM", "Generative AI", "RAG",
    "Prompt Engineering", "OpenAI", "Transformers", "Vector Databases",
    "Supabase", "Firebase", "GitHub Actions", "Terraform", "Nginx",
    "Pytest", "Selenium", "Playwright", "Swagger", "OAuth", "JWT"
]

# Skill aliases for flexible matching across abbreviations and variants
SKILL_ALIASES = {
    "ml": "Machine Learning",
    "machine-learning": "Machine Learning",
    "dl": "Deep Learning",
    "deep-learning": "Deep Learning",
    "ai": "Generative AI",
    "genai": "Generative AI",
    "gen ai": "Generative AI",
    "generative ai": "Generative AI",
    "llms": "LLM",
    "large language model": "LLM",
    "large language models": "LLM",
    "retrieval augmented generation": "RAG",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "cv": "Computer Vision",
    "computer vision": "Computer Vision",
    "js": "JavaScript",
    "ecmascript": "JavaScript",
    "ts": "TypeScript",
    "py": "Python",
    "python3": "Python",
    "tf": "TensorFlow",
    "torch": "PyTorch",
    "k8s": "Kubernetes",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mongo": "MongoDB",
    "mongodb": "MongoDB",
    "aws": "AWS",
    "amazon web services": "AWS",
    "gcp": "GCP",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "microsoft azure": "Azure",
    "react.js": "React",
    "reactjs": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "vue": "Vue.js",
    "vuejs": "Vue.js",
    "node": "Node.js",
    "nodejs": "Node.js",
    "express": "Express.js",
    "expressjs": "Express.js",
    "restful api": "REST API",
    "restful apis": "REST API",
    "rest apis": "REST API",
    "rest api": "REST API",
    "rest": "REST API",
    "ci cd": "CI/CD",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "continuous integration": "CI/CD",
    "continuous deployment": "CI/CD",
    "oop": "OOP",
    "object oriented": "OOP",
    "object-oriented programming": "OOP",
    "scikit learn": "Scikit-Learn",
    "scikit-learn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "a/b test": "A/B Testing",
    "a/b testing": "A/B Testing",
    "ab testing": "A/B Testing",
    "cloud watch": "CloudWatch",
    "data structure": "Data Structures",
    "data structures": "Data Structures",
    "dsa": "Data Structures",
    "algorithm": "Algorithms",
    "algorithms": "Algorithms",
    "system design": "System Design",
    "micro services": "Microservices",
    "microservice": "Microservices",
    "html5": "HTML",
    "css3": "CSS",
    "html/css": "HTML",
    "c sharp": "C#",
    "csharp": "C#",
    "cpp": "C++",
    "c/c++": "C++",
    "sql server": "SQL",
    "sqlite": "SQL",
    "t-sql": "SQL",
    "mysql": "MySQL",
    "big data": "Big Data",
    "data viz": "Data Visualization",
    "data visualization": "Data Visualization",
    "convolutional neural network": "Neural Networks",
    "cnn": "Neural Networks",
    "rnn": "Neural Networks",
    "recurrent neural network": "Neural Networks",
    "neural net": "Neural Networks",
    "neural network": "Neural Networks",
    "neural networks": "Neural Networks",
    "github": "Git",
    "gitlab": "Git",
    "version control": "Git",
    "huggingface": "Hugging Face",
    "unit test": "Unit Testing",
    "unit tests": "Unit Testing",
    "pytest": "Pytest",
    "data cleaning": "Data Cleaning",
    "data preprocessing": "Data Preprocessing",
    "feature engineering": "Feature Engineering",
    "model deployment": "Model Deployment",
    "data pipeline": "Data Pipeline",
    "data pipelines": "Data Pipeline",
    "hypothesis testing": "Hypothesis Testing",
    "apache spark": "Spark",
    "pyspark": "PySpark",
    "google sheets": "Google Sheets",
    "google analytics": "Google Analytics",
    "cloudformation": "CloudFormation",
    "load balancing": "Load Balancing",
    "bash scripting": "Bash",
    "shell scripting": "Bash",
    "problem-solving": "Problem Solving",
    "critical-thinking": "Critical Thinking",
    "time-management": "Time Management",
    "analytical skills": "Analytical Thinking",
    "attention to detail": "Attention to Detail",
}


def get_all_known_skills():
    """Return sorted set of all technical and soft skills in the taxonomy."""
    skills = set(EXTRA_TECHNICAL_SKILLS)
    for role_data in JOB_ROLES.values():
        skills.update(role_data.get("technical_skills", []))
        skills.update(role_data.get("soft_skills", []))
        skills.update(role_data.get("ats_keywords", []))
    skills.update(SKILL_ALIASES.values())
    return sorted(skills)


# Course & learning resource catalog mapped to skills
COURSE_CATALOG = {
    "AWS": {
        "title": "AWS Cloud Practitioner",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Learn AWS core services, IAM, storage, and cloud architecture fundamentals.",
        "icon": "☁️",
        "url": "https://www.coursera.org/learn/aws-cloud-practitioner",
        "docs_url": "https://docs.aws.amazon.com/"
    },
    "Docker": {
        "title": "Docker Mastery",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Master Docker containers, Dockerfiles, Compose, and deployment workflows.",
        "icon": "🐳",
        "url": "https://www.udemy.com/course/docker-mastery/",
        "docs_url": "https://docs.docker.com/get-started/"
    },
    "Deep Learning": {
        "title": "Deep Learning Specialization",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Neural networks, CNNs, RNNs, and sequence models specialization by Andrew Ng.",
        "icon": "🧠",
        "url": "https://www.coursera.org/specializations/deep-learning",
        "docs_url": "https://www.deeplearning.ai/"
    },
    "TensorFlow": {
        "title": "TensorFlow Developer Certificate",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Build, train, and deploy neural networks with TensorFlow and Keras.",
        "icon": "🔶",
        "url": "https://www.coursera.org/professional-certificates/tensorflow-in-practice",
        "docs_url": "https://www.tensorflow.org/tutorials"
    },
    "PyTorch": {
        "title": "PyTorch for Deep Learning",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Learn PyTorch tensors, autograd, and modern deep learning architectures.",
        "icon": "🔥",
        "url": "https://www.udemy.com/course/pytorch-for-deep-learning/",
        "docs_url": "https://pytorch.org/tutorials/"
    },
    "Kubernetes": {
        "title": "Kubernetes for Beginners",
        "platform": "Udemy",
        "level": "advanced",
        "description": "Learn Kubernetes orchestration, pods, deployments, and Helm charts.",
        "icon": "⚙️",
        "url": "https://www.udemy.com/course/learn-kubernetes/",
        "docs_url": "https://kubernetes.io/docs/tutorials/"
    },
    "REST API": {
        "title": "RESTful APIs with Python & Flask",
        "platform": "Udemy",
        "level": "beginner",
        "description": "Design and build secure, well-documented REST APIs.",
        "icon": "🔗",
        "url": "https://www.udemy.com/course/rest-api-flask-and-python/",
        "docs_url": "https://restfulapi.net/"
    },
    "SQL": {
        "title": "The Complete SQL Bootcamp",
        "platform": "Udemy",
        "level": "beginner",
        "description": "Master SQL queries, joins, aggregations, window functions, and schema design.",
        "icon": "🗄️",
        "url": "https://www.udemy.com/course/the-complete-sql-bootcamp/",
        "docs_url": "https://www.postgresql.org/docs/current/tutorial.html"
    },
    "React": {
        "title": "React - The Complete Guide",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Build interactive UIs with React hooks, state management, and routing.",
        "icon": "⚛️",
        "url": "https://www.udemy.com/course/react-the-complete-guide/",
        "docs_url": "https://react.dev/learn"
    },
    "JavaScript": {
        "title": "JavaScript Zero to Hero",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Master modern ES6+ JavaScript fundamentals, async programming, and DOM APIs.",
        "icon": "📜",
        "url": "https://www.coursera.org/learn/javascript",
        "docs_url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"
    },
    "Python": {
        "title": "Python for Everybody",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Complete Python programming specialization from syntax to data structures.",
        "icon": "🐍",
        "url": "https://www.coursera.org/specializations/python",
        "docs_url": "https://docs.python.org/3/tutorial/"
    },
    "Machine Learning": {
        "title": "Machine Learning Specialization",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Supervised and unsupervised ML algorithms with Andrew Ng.",
        "icon": "🤖",
        "url": "https://www.coursera.org/specializations/machine-learning-introduction",
        "docs_url": "https://scikit-learn.org/stable/user_guide.html"
    },
    "Scikit-Learn": {
        "title": "Applied Machine Learning with Scikit-Learn",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Build preprocessing pipelines, classifiers, and model evaluation workflows.",
        "icon": "🧪",
        "url": "https://www.coursera.org/learn/python-machine-learning",
        "docs_url": "https://scikit-learn.org/stable/getting_started.html"
    },
    "NLP": {
        "title": "Natural Language Processing Specialization",
        "platform": "Coursera",
        "level": "advanced",
        "description": "Master NLP with vector embeddings, sequence models, attention, and transformers.",
        "icon": "💬",
        "url": "https://www.coursera.org/specializations/natural-language-processing",
        "docs_url": "https://huggingface.co/learn/nlp-course/"
    },
    "Computer Vision": {
        "title": "Computer Vision with OpenCV & Python",
        "platform": "Udemy",
        "level": "advanced",
        "description": "Learn image processing, object detection, and deep learning vision models.",
        "icon": "👁️",
        "url": "https://www.udemy.com/course/python-for-computer-vision-with-opencv-and-deep-learning/",
        "docs_url": "https://docs.opencv.org/"
    },
    "MLOps": {
        "title": "Machine Learning Engineering for Production (MLOps)",
        "platform": "Coursera",
        "level": "advanced",
        "description": "Deploy, monitor, and maintain ML models reliably in production.",
        "icon": "🚀",
        "url": "https://www.coursera.org/specializations/machine-learning-engineering-for-production-mlops",
        "docs_url": "https://ml-ops.org/"
    },
    "Model Deployment": {
        "title": "Deploying Machine Learning Models in Production",
        "platform": "Coursera",
        "level": "advanced",
        "description": "Package ML models into APIs, containers, and scalable cloud endpoints.",
        "icon": "📦",
        "url": "https://www.coursera.org/learn/deploying-machine-learning-models-in-production",
        "docs_url": "https://fastapi.tiangolo.com/"
    },
    "FastAPI": {
        "title": "FastAPI - The Complete Course",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Build high-performance Python APIs with automatic OpenAPI docs and Pydantic.",
        "icon": "⚡",
        "url": "https://www.udemy.com/course/fastapi-the-complete-course/",
        "docs_url": "https://fastapi.tiangolo.com/tutorial/"
    },
    "Pandas": {
        "title": "Data Analysis with Python & Pandas",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Clean, transform, and aggregate tabular datasets using Pandas and NumPy.",
        "icon": "🐼",
        "url": "https://www.coursera.org/learn/data-analysis-with-python",
        "docs_url": "https://pandas.pydata.org/docs/getting_started/"
    },
    "NumPy": {
        "title": "Python for Data Science and Scientific Computing",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Vectorized numerical computing and linear algebra with NumPy.",
        "icon": "🔢",
        "url": "https://www.coursera.org/learn/python-for-applied-data-science-ai",
        "docs_url": "https://numpy.org/doc/stable/user/quickstart.html"
    },
    "Tableau": {
        "title": "Tableau Data Visualization",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Create interactive dashboards and executive reports with Tableau.",
        "icon": "📊",
        "url": "https://www.coursera.org/learn/data-visualization-tableau",
        "docs_url": "https://help.tableau.com/current/guides/get-started-tutorial/en-us/get-started-tutorial-home.htm"
    },
    "Power BI": {
        "title": "Microsoft Power BI Desktop",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Master DAX, data modeling, and BI dashboards in Power BI.",
        "icon": "📈",
        "url": "https://www.udemy.com/course/microsoft-power-bi-up-running-with-power-bi-desktop/",
        "docs_url": "https://learn.microsoft.com/en-us/power-bi/"
    },
    "Terraform": {
        "title": "Terraform for Cloud Infrastructure",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Provision and version cloud resources with Infrastructure as Code.",
        "icon": "🏗️",
        "url": "https://www.udemy.com/course/terraform-beginner-to-advanced/",
        "docs_url": "https://developer.hashicorp.com/terraform/tutorials"
    },
    "Git": {
        "title": "Git & GitHub Masterclass",
        "platform": "Udemy",
        "level": "beginner",
        "description": "Branching, rebasing, pull requests, and collaborative version control.",
        "icon": "🔀",
        "url": "https://www.udemy.com/course/git-and-github-masterclass/",
        "docs_url": "https://git-scm.com/doc"
    },
    "Java": {
        "title": "Java Programming Masterclass",
        "platform": "Udemy",
        "level": "beginner",
        "description": "Core Java, OOP, collections, concurrency, and backend fundamentals.",
        "icon": "☕",
        "url": "https://www.udemy.com/course/java-the-complete-java-developer-course/",
        "docs_url": "https://dev.java/learn/"
    },
    "TypeScript": {
        "title": "Understanding TypeScript",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Add static type safety to modern JavaScript and React/Node apps.",
        "icon": "🔷",
        "url": "https://www.udemy.com/course/understanding-typescript/",
        "docs_url": "https://www.typescriptlang.org/docs/"
    },
    "Data Visualization": {
        "title": "Data Visualization with Python",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Communicate insights clearly with charts, plots, and storytelling.",
        "icon": "📊",
        "url": "https://www.coursera.org/learn/python-for-data-visualization",
        "docs_url": "https://matplotlib.org/stable/tutorials/index.html"
    },
    "Statistics": {
        "title": "Statistics & Probability",
        "platform": "Khan Academy",
        "level": "beginner",
        "description": "Foundational probability, distributions, hypothesis testing, and inference.",
        "icon": "📐",
        "url": "https://www.khanacademy.org/math/statistics-probability",
        "docs_url": "https://www.khanacademy.org/math/statistics-probability"
    },
    "CI/CD": {
        "title": "CI/CD Pipelines with GitHub Actions & Docker",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Automate testing, builds, and deployments using CI/CD pipelines.",
        "icon": "🔄",
        "url": "https://www.udemy.com/course/learn-devops-ci-cd-with-jenkins/",
        "docs_url": "https://docs.github.com/en/actions"
    },
    "Linux": {
        "title": "Linux Mastery",
        "platform": "Udemy",
        "level": "beginner",
        "description": "Master shell commands, permissions, processes, and server administration.",
        "icon": "🐧",
        "url": "https://www.udemy.com/course/linux-mastery/",
        "docs_url": "https://linuxjourney.com/"
    },
    "Node.js": {
        "title": "Node.js - The Complete Course",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Build scalable backend APIs and services with Node.js and Express.",
        "icon": "🟢",
        "url": "https://www.udemy.com/course/the-complete-nodejs-developer-course/",
        "docs_url": "https://nodejs.org/en/learn"
    },
    "Spark": {
        "title": "Apache Spark with Python",
        "platform": "Udemy",
        "level": "advanced",
        "description": "Distributed big data processing and ETL pipelines with PySpark.",
        "icon": "⚡",
        "url": "https://www.udemy.com/course/spark-and-python-for-big-data-with-pyspark/",
        "docs_url": "https://spark.apache.org/docs/latest/"
    },
    "Excel": {
        "title": "Excel Skills for Business",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Master formulas, pivot tables, lookups, and business reporting in Excel.",
        "icon": "📗",
        "url": "https://www.coursera.org/specializations/excel",
        "docs_url": "https://support.microsoft.com/en-us/excel"
    },
    "System Design": {
        "title": "System Design Interview Prep",
        "platform": "YouTube",
        "level": "advanced",
        "description": "Learn distributed architecture, caching, load balancing, and database scaling.",
        "icon": "🏛️",
        "url": "https://www.youtube.com/results?search_query=system+design",
        "docs_url": "https://github.com/donnemartin/system-design-primer"
    },
    "Data Structures": {
        "title": "Data Structures & Algorithms",
        "platform": "Coursera",
        "level": "beginner",
        "description": "Master arrays, trees, graphs, hash maps, and algorithmic problem solving.",
        "icon": "🌳",
        "url": "https://www.coursera.org/specializations/data-structures-algorithms",
        "docs_url": "https://visualgo.net/en"
    },
    "Algorithms": {
        "title": "Algorithms Specialization",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Divide & conquer, graph algorithms, greedy strategies, and dynamic programming.",
        "icon": "🧩",
        "url": "https://www.coursera.org/specializations/algorithms",
        "docs_url": "https://cp-algorithms.com/"
    },
    "Feature Engineering": {
        "title": "Feature Engineering for Machine Learning",
        "platform": "Coursera",
        "level": "intermediate",
        "description": "Encode, scale, and engineer predictive features from tabular and text data.",
        "icon": "🛠️",
        "url": "https://www.coursera.org/learn/feature-engineering",
        "docs_url": "https://scikit-learn.org/stable/modules/preprocessing.html"
    },
    "A/B Testing": {
        "title": "A/B Testing by Google",
        "platform": "Udacity",
        "level": "intermediate",
        "description": "Design controlled experiments, choose metrics, and analyze statistical significance.",
        "icon": "⚖️",
        "url": "https://www.udacity.com/course/ab-testing--ud257",
        "docs_url": "https://www.evanmiller.org/ab-testing/"
    },
    "PostgreSQL": {
        "title": "SQL and PostgreSQL: The Complete Developer's Guide",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Indexes, query optimization, transactions, and relational modeling in PostgreSQL.",
        "icon": "🐘",
        "url": "https://www.udemy.com/course/sql-and-postgresql/",
        "docs_url": "https://www.postgresql.org/docs/"
    },
    "Testing": {
        "title": "Automated Software Testing with Python & Pytest",
        "platform": "Udemy",
        "level": "intermediate",
        "description": "Write unit, integration, and API tests for reliable production code.",
        "icon": "✅",
        "url": "https://www.udemy.com/course/automated-software-testing-with-python/",
        "docs_url": "https://docs.pytest.org/en/stable/"
    },
}
