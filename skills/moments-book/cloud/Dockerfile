FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends nodejs ffmpeg gcc libc6-dev fonts-wqy-zenhei tzdata \
    && apt-get clean
WORKDIR /opt/photobook
COPY requirements.txt ./
COPY cloud/requirements.txt cloud/
RUN python -m pip install --no-cache-dir -r cloud/requirements.txt
COPY scripts/ scripts/
COPY assets/ assets/
COPY references/ references/
COPY agents/ agents/
COPY SKILL.md ./
RUN chmod -R a+rX /opt/photobook && useradd -m -u 10001 worker && install -d -m 700 -o worker /work
ENV PHOTOBOOK_RUNTIME=cloud PHOTOBOOK_CLIENT=mobile PYTHONDONTWRITEBYTECODE=1
USER worker
WORKDIR /work
ENTRYPOINT ["sh","/opt/photobook/scripts/mobile.sh"]
CMD ["doctor"]
