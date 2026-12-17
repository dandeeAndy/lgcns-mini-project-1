$backendRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../backend')).Path
$demoRoot = Join-Path $env:LOCALAPPDATA 'til-fe1-demo'
New-Item -ItemType Directory -Path $demoRoot -Force | Out-Null
$databasePath = (Join-Path $demoRoot 'til').Replace('\', '/')

$env:JWT_SECRET = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:TIL_DB_USERNAME = 'sa'
$env:TIL_DB_PASSWORD = ''

Push-Location $backendRoot
try {
  & .\mvnw.cmd -q -DskipTests package
  if ($LASTEXITCODE -ne 0) { throw 'Spring 빌드에 실패했습니다.' }

  $jar = Join-Path $backendRoot 'target/MiniProject1-0.0.1-SNAPSHOT.jar'
  & java -jar $jar `
    "--spring.datasource.url=jdbc:h2:file:$databasePath;MODE=MariaDB" `
    '--spring.datasource.driver-class-name=org.h2.Driver' `
    '--spring.datasource.username=sa' `
    '--spring.datasource.password=' `
    '--spring.jpa.hibernate.ddl-auto=update' `
    '--spring.jpa.show-sql=false'
} finally {
  Pop-Location
}
