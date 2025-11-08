import google.generativeai as genai
genai.configure(api_key="AIzaSyBVElKGvnGYoU6ubnDh39X0Q2AafpQWgF8")

for m in genai.list_models():
    print(m.name)
