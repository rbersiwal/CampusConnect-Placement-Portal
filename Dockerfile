FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8000
ENV DATABASE_URL=sqlite:////var/lib/campusconnect/placement.db
ENV UPLOAD_DIR=/var/lib/campusconnect/uploads
RUN mkdir -p /var/lib/campusconnect
VOLUME ["/var/lib/campusconnect"]
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
