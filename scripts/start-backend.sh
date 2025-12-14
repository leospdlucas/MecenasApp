#!/bin/bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-arm64
export PATH=$JAVA_HOME/bin:$PATH

cd /app/Mecenas-App-Java/server

# Carregar variáveis de ambiente
if [ -f .env ]; then
  export $(cat .env | grep -v '^#' | xargs)
fi

# Iniciar Spring Boot
java -jar target/server-0.2.1.jar --server.port=8080
