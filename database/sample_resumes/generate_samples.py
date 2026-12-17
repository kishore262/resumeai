"""Generate the sample test resumes (PDF + DOCX) and sample job descriptions.

Run from the backend virtual environment:
    python ../database/sample_resumes/generate_samples.py
The personas are fictional and use reserved example domains.
"""
from pathlib import Path

from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).resolve().parent

RESUMES = {
    "priya_sharma_data_science": {
        "name": "Priya Sharma",
        "contact": "priya.sharma@student.test | +91 98765 43210 | linkedin.com/in/priya-sharma-demo | github.com/priyasharma-demo",
        "sections": [
            ("Summary", ["Final-year Computer Science student passionate about data analysis and machine learning. Quick learner who enjoys turning raw data into insights."]),
            ("Education", ["B.Tech in Computer Science and Engineering", "Sunrise Institute of Technology, Pune | 2021 - 2025 | CGPA: 8.6/10", "Class XII, Green Valley Senior Secondary School | 2021 | 91%"]),
            ("Technical Skills", ["Languages: Python, SQL, C", "Libraries: Pandas, NumPy, Matplotlib, Seaborn, Scikit-learn", "Tools: Jupyter Notebook, Excel, Git, GitHub, Tableau"]),
            ("Projects", [
                "Customer Churn Prediction | Python, Scikit-learn, Pandas",
                "• Built a classification model on 7,000 telecom customer records using logistic regression and random forests.",
                "• Performed exploratory data analysis and feature engineering; improved recall by 18% over the baseline.",
                "Sales Dashboard Analysis | SQL, Excel, Tableau",
                "• Wrote SQL queries to analyze 2 years of retail sales data and built a Tableau dashboard for regional managers.",
                "• Presented findings to faculty and peers, identifying three under-performing product categories.",
                "COVID-19 Data Visualization | Python, Matplotlib, Seaborn",
                "• Cleaned and visualized public datasets to compare vaccination trends across 30 countries.",
            ]),
            ("Internships", [
                "Data Analyst Intern, Insight Analytics Pvt Ltd | Jun 2024 - Aug 2024",
                "• Automated weekly reporting with Python and Pandas, reducing manual effort by 6 hours per week.",
                "• Collaborated with a team of 4 analysts to clean and validate customer survey data.",
            ]),
            ("Certifications", ["Google Data Analytics Professional Certificate - Coursera", "Python for Data Science - NPTEL", "SQL (Intermediate) - HackerRank"]),
            ("Achievements", ["Led a team of 3 to the finals of the college data hackathon 2024", "Coordinator, Data Science Club - conducted workshops for 120+ students"]),
        ],
    },
    "arjun_mehta_full_stack": {
        "name": "Arjun Mehta",
        "contact": "arjun.mehta@student.test | +91 91234 56780 | github.com/arjunmehta-demo | linkedin.com/in/arjun-mehta-demo",
        "sections": [
            ("Profile", ["Computer Science undergraduate who builds full stack web applications with the MERN stack. Strong problem solving skills with 300+ problems solved on LeetCode."]),
            ("Education", ["Bachelor of Engineering in Information Technology", "Riverside College of Engineering, Bengaluru | 2021 - 2025 | CGPA 8.1"]),
            ("Skills", ["Languages: JavaScript, TypeScript, Python, Java", "Frontend: React, Redux, HTML5, CSS3, Tailwind CSS, Bootstrap", "Backend: Node.js, Express.js, REST APIs, JWT", "Databases: MongoDB, MySQL", "Tools: Git, GitHub, Postman, VS Code, Docker"]),
            ("Projects", [
                "CampusConnect - Student Event Platform | React, Node.js, Express, MongoDB",
                "• Developed a full stack event management platform used by 500+ students with role-based access using JWT.",
                "• Designed REST APIs and MongoDB schemas; optimized queries to reduce page load time by 40%.",
                "ShopEasy E-commerce Store | React, Redux, Express, MySQL",
                "• Implemented cart, checkout and an admin panel; deployed with Docker on a Linux VM.",
                "DevChat - Real-time Chat App | Node.js, Socket.io, React",
                "• Built real-time messaging with typing indicators and message history.",
            ]),
            ("Experience", [
                "Web Developer Intern, BrightCode Solutions | Jan 2024 - Jun 2024",
                "• Built reusable React components and integrated REST APIs for a client dashboard.",
                "• Collaborated with designers in an agile scrum team and wrote unit tests with Jest.",
            ]),
            ("Certifications", ["Responsive Web Design - freeCodeCamp", "Meta Front-End Developer - Coursera"]),
        ],
    },
    "rahul_verma_java_backend": {
        "name": "Rahul Verma",
        "contact": "rahul.verma@student.test | +91 99887 76655 | github.com/rahulverma-demo",
        "sections": [
            ("Career Objective", ["Aspiring Java backend developer seeking an entry-level role to build scalable enterprise applications."]),
            ("Education", ["MCA - Master of Computer Applications", "Lakeview University, Hyderabad | 2023 - 2025 | CGPA 8.9/10", "BCA, Lakeview University | 2020 - 2023 | 78%"]),
            ("Technical Skills", ["Java, Spring Boot, Hibernate, JDBC, Servlets, JSP", "MySQL, PostgreSQL, SQL", "Maven, Git, IntelliJ, Postman, JUnit", "OOP, Data Structures and Algorithms, DBMS"]),
            ("Projects", [
                "Hospital Management System | Java, Spring Boot, MySQL",
                "• Designed a REST API with Spring Boot and Hibernate for patient records, appointments and billing.",
                "• Implemented role-based security and wrote JUnit tests achieving 75% coverage.",
                "Online Banking Simulator | Java, Servlets, JSP, JDBC",
                "• Built account, transfer and statement modules following the MVC pattern.",
            ]),
            ("Certifications", ["Oracle Certified Associate, Java SE 8 Programmer", "Spring Framework Essentials - Udemy"]),
        ],
    },
    # --- Faculty (teaching) resumes: evaluated on the academic track -------------
    "lakshmi_rao_ece_faculty": {
        "name": "Lakshmi Rao",
        "contact": "lakshmi.rao@faculty.test | +91 90000 11122 | orcid.org/0000-0002-1825-0097",
        "sections": [
            ("Career Objective", ["Assistant Professor in Electronics and Communication Engineering seeking to contribute to teaching and research in VLSI and embedded systems."]),
            ("Education", [
                "Ph.D. in Electronics and Communication Engineering (Pursuing, thesis submitted)",
                "Riverbend Technological University, Hyderabad | 2020 - 2025",
                "M.Tech in VLSI Design",
                "Riverbend Technological University, Hyderabad | 2016 - 2018 | CGPA 8.4/10",
                "B.Tech in Electronics and Communication Engineering",
                "Lakeview College of Engineering, Warangal | 2012 - 2016 | 78%",
            ]),
            ("Teaching Experience", [
                "Assistant Professor, Department of ECE, Sunrise Institute of Technology | Jun 2018 - Present",
                "• Taught Digital Electronics, VLSI Design, Microprocessors and Embedded Systems to UG students.",
                "• Coordinated the VLSI lab and guided 12 B.Tech final-year projects.",
            ]),
            ("Subjects Taught", ["Digital Electronics, VLSI Design, Microprocessors and Microcontrollers, Embedded Systems, Signals and Systems"]),
            ("Research Interests", ["Low-power VLSI design, Hardware security, Embedded machine learning"]),
            ("Journal Publications", [
                "1. L. Rao, K. Varma, \"Low-power SRAM cell design using FinFET\", International Journal of Electronics, vol. 110, no. 4, pp. 612-628, 2023 (SCIE, Taylor & Francis).",
                "2. L. Rao, P. Reddy, \"Hardware Trojan detection using side-channel analysis\", Microelectronics Journal, Elsevier, vol. 128, 2022 (Scopus).",
                "3. L. Rao, \"Approximate multipliers for edge AI accelerators\", Journal of Circuits, Systems and Computers, vol. 31, 2022 (Scopus).",
                "4. L. Rao, S. Naidu, \"FPGA implementation of AES with reduced area\", International Journal of Engineering Research and Technology, vol. 9, 2020.",
                "5. L. Rao, \"Survey of low-power design techniques\", Journal of Emerging Technologies and Innovative Research, vol. 7, 2019 (UGC-CARE).",
            ]),
            ("Conference Publications", [
                "1. L. Rao, K. Varma, \"Leakage reduction in 7nm SRAM\", IEEE International Conference on VLSI Design (VLSID), 2023.",
                "2. L. Rao, \"Lightweight cryptography on RISC-V\", Proceedings of the International Conference on Embedded Systems, Springer, 2021.",
                "3. L. Rao, \"Clock gating for IoT processors\", National Conference on Recent Trends in Electronics, 2019.",
            ]),
            ("Workshops / FDPs Attended", [
                "AICTE ATAL FDP on VLSI Design and Verification, NIT Warangal, 2023",
                "FDP on Embedded Systems and IoT, JNTU Hyderabad, 2022",
                "STTP on Machine Learning for Hardware, IIIT Hyderabad, 2021",
                "Workshop on Cadence Tools, 2019",
            ]),
            ("Certifications", ["NPTEL: VLSI Physical Design (Elite), 2022", "NPTEL: Embedded Systems Design with ARM (Elite + Silver), 2021"]),
            ("Professional Memberships", ["IEEE Member (No. 98765432)", "ISTE Life Member (LM 123456)"]),
        ],
    },
    "suresh_kumar_cse_faculty": {
        "name": "Suresh Kumar",
        "contact": "suresh.kumar@faculty.test | +91 90000 33344 | scholar.google.com/citations?user=Ab12Cd34Ef | orcid.org/0000-0003-1234-567X",
        "sections": [
            ("Profile Summary", ["Associate Professor in Computer Science and Engineering with 14 years of teaching and research experience in machine learning and data mining."]),
            ("Education", [
                "Ph.D. in Computer Science and Engineering, Riverbend Technological University | 2014 (Awarded)",
                "M.Tech in Computer Science and Engineering, Riverbend Technological University | 2009 | 81%",
                "B.Tech in Computer Science and Engineering, Lakeview College of Engineering | 2007",
            ]),
            ("Teaching Experience", [
                "Associate Professor, Department of CSE, Sunrise Institute of Technology | Jul 2017 - Present",
                "Assistant Professor, Department of CSE, Lakeview College of Engineering | Jun 2010 - Jun 2017",
            ]),
            ("Subjects Taught", ["Machine Learning, Data Mining, Design and Analysis of Algorithms, Database Management Systems, Python Programming"]),
            ("Research Interests", ["Machine learning, Explainable AI, Educational data mining"]),
            ("Journal Publications", [
                "1. S. Kumar et al., \"Explainable credit scoring with gradient boosting\", Expert Systems with Applications, Elsevier, vol. 213, 2023 (SCIE).",
                "2. S. Kumar, \"Predicting student dropout with ensemble learning\", Education and Information Technologies, Springer, 2022 (SCIE, Scopus).",
                "3. S. Kumar, \"Feature selection for high-dimensional data\", IEEE Access, vol. 9, 2021 (SCIE).",
                "4. S. Kumar, \"Federated learning for healthcare records\", Journal of Ambient Intelligence and Humanized Computing, Springer, 2021 (Scopus).",
                "5. S. Kumar, \"Clustering of learner behaviour\", International Journal of Information Technology, Springer, 2020 (Scopus).",
                "6. S. Kumar, \"Text mining of course feedback\", Journal of King Saud University - Computer and Information Sciences, 2020 (Scopus).",
                "7. S. Kumar, \"Hybrid recommender systems\", International Journal of Advanced Computer Science and Applications, 2019 (Scopus).",
                "8. S. Kumar, \"Association rule mining in retail\", International Journal of Computer Applications, vol. 182, 2018.",
                "9. S. Kumar, \"Decision trees for medical diagnosis\", International Journal of Engineering and Technology, 2017.",
                "10. S. Kumar, \"A survey of data mining tools\", Journal of Computer Science and Engineering, 2015 (UGC-CARE).",
                "11. S. Kumar, \"Outlier detection using k-NN\", International Journal of Computer Science Issues, 2013.",
            ]),
            ("Conference Publications", [
                "1. S. Kumar, \"Explainable models for admissions\", IEEE International Conference on Data Mining Workshops, 2022.",
                "2. S. Kumar, \"Deep learning for MOOC dropout\", Proceedings of the ACM India Joint International Conference on Data Science, 2020.",
            ]),
            ("Patents", ["Indian Patent Application 202241012345 A, \"System for adaptive learning path recommendation\", published 2022."]),
            ("Research Projects", ["AICTE Research Promotion Scheme (RPS), \"Early warning system for student dropout\", Rs. 12 lakhs, 2021-2023 (Principal Investigator)."]),
            ("Ph.D. Guidance", ["2 Ph.D. scholars awarded, 3 scholars pursuing under my guidance at Riverbend Technological University."]),
            ("Workshops / FDPs Attended", [
                "AICTE ATAL FDP on Explainable AI, IIT Madras, 2023",
                "FDP on Deep Learning, NIT Trichy, 2021",
                "STTP on Data Science, IIIT Hyderabad, 2019",
            ]),
            ("Professional Memberships", ["Senior Member, IEEE", "Life Member, ISTE", "Life Member, CSI"]),
            ("Administrative Responsibilities", ["NBA accreditation coordinator for CSE (2019-2022)", "Member, Board of Studies, CSE"]),
        ],
    },
}

JOB_DESCRIPTIONS = {
    "jd_data_scientist.txt": """Junior Data Scientist - FinTech Analytics Team

We are looking for a Junior Data Scientist to build predictive models for credit risk.
Responsibilities:
- Build, validate and deploy machine learning models using Python and Scikit-learn
- Perform statistical analysis and hypothesis testing on large datasets
- Write complex SQL queries and work with Apache Spark for big data processing
- Create dashboards in Power BI to communicate results to stakeholders
Requirements:
- Bachelor's degree in Computer Science, Statistics or related field
- 0-2 years of experience; internships count
- Strong knowledge of Pandas, NumPy, Machine Learning, Deep Learning and Statistics
- Experience with TensorFlow or PyTorch is a plus
- Excellent communication and teamwork skills
""",
    "jd_full_stack.txt": """Full Stack Developer (MERN) - Product Startup

Responsibilities:
- Develop responsive web applications using React, TypeScript and Next.js
- Build REST APIs and GraphQL services with Node.js and Express.js
- Design MongoDB and PostgreSQL schemas
- Set up CI/CD pipelines and deploy services with Docker on AWS
Requirements:
- 1+ years of experience building production web apps
- Strong JavaScript, HTML, CSS and Git skills
- Unit testing with Jest; familiarity with Redis caching is a bonus
""",
    "jd_java_backend.txt": """Java Backend Engineer

Requirements:
- B.Tech/MCA in Computer Science
- Strong Java, OOP and Data Structures fundamentals
- Experience with Spring Boot, Hibernate, Microservices and REST APIs
- Working knowledge of MySQL, Docker, Kubernetes and Kafka
- Exposure to AWS and CI/CD with Jenkins
- 2+ years of experience preferred
""",
}


def write_pdf(path: Path, data: dict):
    styles = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=styles["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=3)
    body = ParagraphStyle("b", parent=styles["BodyText"], fontSize=9.5, leading=12)
    story = [Paragraph(data["name"], styles["Title"]), Paragraph(data["contact"], body), Spacer(1, 6)]
    for title, lines in data["sections"]:
        story.append(Paragraph(title.upper(), h))
        for line in lines:
            story.append(Paragraph(line.replace("&", "&amp;"), body))
    SimpleDocTemplate(str(path), pagesize=A4, topMargin=36, bottomMargin=36, leftMargin=42, rightMargin=42).build(story)


def write_docx(path: Path, data: dict):
    doc = Document()
    doc.styles["Normal"].font.size = Pt(10)
    doc.add_heading(data["name"], level=0)
    doc.add_paragraph(data["contact"])
    for title, lines in data["sections"]:
        doc.add_heading(title.upper(), level=2)
        for line in lines:
            doc.add_paragraph(line)
    doc.save(str(path))


if __name__ == "__main__":
    for stem, data in RESUMES.items():
        write_pdf(OUT / f"{stem}.pdf", data)
        write_docx(OUT / f"{stem}.docx", data)
    jd_dir = OUT.parent / "sample_job_descriptions"
    jd_dir.mkdir(exist_ok=True)
    for name, text in JOB_DESCRIPTIONS.items():
        (jd_dir / name).write_text(text, encoding="utf-8")
    print("Sample resumes and job descriptions written to", OUT.parent)
