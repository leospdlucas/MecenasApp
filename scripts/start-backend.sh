#!/bin/bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-arm64
export PATH=/tmp/apache-maven-3.9.5/bin:$JAVA_HOME/bin:$PATH

cd /app/Mecenas-App-Java/server

# Carregar variáveis de ambiente
if [ -f .env ]; then
  export $(cat .env | grep -v '^#' | xargs)
fi

# Iniciar com maven spring-boot:run
mvn spring-boot:run -DskipTests -Dmaven.test.skip=true -Dspring-boot.run.arguments="--server.port=8080"
