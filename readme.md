             START
               |
         Router Node
          /        \
 output_mode=0   output_mode=1
       |              |
 Markdown Node    JSON Node
       \            /
            END

uvicorn main:app --reload --host 0.0.0.0 --port 8002

chainlit run chainlit_app.py --port 8000# Demo-Projects

echo "# Demo-Projects" >> README.md
git init
git add README.md
git commit -m "first commit"
git branch -M main
git remote add origin git@github.com:M3-Ibrahim/Demo-Projects.git
git push -u origin main