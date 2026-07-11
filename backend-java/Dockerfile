# Build multi-stage: compila com Maven, roda só o JAR num JRE enxuto.
FROM eclipse-temurin:21-jdk AS build
WORKDIR /app
COPY .mvn/ .mvn/
COPY mvnw pom.xml ./
RUN ./mvnw -q dependency:go-offline
COPY src ./src
RUN ./mvnw -q clean package -DskipTests

FROM eclipse-temurin:21-jre
WORKDIR /app
COPY --from=build /app/target/*.jar app.jar
# Render injeta a porta em $PORT; o app lê server.port=${PORT:8001}.
EXPOSE 8001
ENTRYPOINT ["java", "-jar", "app.jar"]
