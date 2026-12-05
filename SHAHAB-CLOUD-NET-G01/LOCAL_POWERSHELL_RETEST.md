# بازآزمون محلی پاورشل — مقایسه فقط‌خواندنی

این فرمان‌ها را مالک در PowerShell ویندوز اجرا کند؛ از همان URL عمومی گردشگری استفاده می‌کنند. فقط یک GET می‌فرستند، اعتبارسنجی پیش‌فرض TLS را نگه می‌دارند، redirect را دنبال نمی‌کنند و بدنه/هدرها را در فایل موقت محلی می‌گذارند. خروجی verbose فقط خطوط انتخابی را چاپ می‌کند و مقدار/نشانی پراکسی چاپ نمی‌شود. فایل خام بدنه یا header را عمومی ارسال نکنید.

## فرمان ۱ — یک GET تشخیصی

```powershell
$h=Join-Path $env:TEMP 'shahab-g01-tourism.headers.txt';$b=Join-Path $env:TEMP 'shahab-g01-tourism.body.txt';& curl.exe -q --silent --show-error --verbose --proto '=https' --connect-timeout 10 --max-time 30 --max-redirs 0 --request GET --dump-header $h --output $b --write-out "`nhttp=%{http_code} verify=%{ssl_verify_result} tls=%{ssl_version} total=%{time_total}`n" 'https://www.tourismbank.ir/' 2>&1 | ForEach-Object {$s="$_";if($s -match 'Uses proxy env variable'){'proxy_env=detected'}elseif($s -match 'CONNECT www\.tourismbank\.ir:443'){'CONNECT target=www.tourismbank.ir:443'}elseif($s -match 'CONNECT tunnel established'){'CONNECT tunnel=established'}elseif($s -match '^< HTTP/|^\* SSL certificate verify ok|^\* subject:|^\* issuer:|^http='){$s}}
```

## فرمان ۲ — خلاصهٔ header و بدنهٔ تشخیصی پالایش‌شده

```powershell
$h=Join-Path $env:TEMP 'shahab-g01-tourism.headers.txt';$b=Join-Path $env:TEMP 'shahab-g01-tourism.body.txt';Get-Content $h | ForEach-Object {$s="$_";if($s -match '^(HTTP/|Content-Type:|Content-Length:|Retry-After:|Location:)'){$s}elseif($s -match '^Server:'){'Server: present (value withheld)'}elseif($s -match '^Via:'){'Via: present (value withheld)'}};$d=(Get-Content $b -Raw) -replace '(?i)https?://\S+','[URL]' -replace '(?:\d{1,3}\.){3}\d{1,3}','[IP]' -replace '[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}','[EMAIL]';if($d.Length -gt 300){$d=$d.Substring(0,300)};"diagnostic=$d";"body_sha256=$((Get-FileHash $b -Algorithm SHA256).Hash)"
```

برای مقایسه، فقط status، `verify`, TLS، CONNECT/issuer و excerpt پالایش‌شده را در پاسخ بفرستید؛ نشانی پراکسی، هدرهای کامل، فایل خام، کوکی یا اطلاعات حساب را ارسال نکنید. اگر محتوای فایل محلی صفحهٔ واقعی بانک باشد، آن را به‌عنوان دادهٔ عمومی اما خارج از این درخواست، کامل paste نکنید؛ فقط وضعیت و hash کافی است.
