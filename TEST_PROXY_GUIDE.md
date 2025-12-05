# Testing Proxy Support - Complete Guide

## 🎯 Overview

This guide covers testing the proxy support feature both locally and on the Apify platform.

## 🔴 Important: Local vs Cloud Testing

**Local Testing:**
- ✅ Verifies configuration parsing
- ✅ Checks error handling
- ❌ **Cannot use real Apify proxies** (requires cloud environment)
- ⚠️ Will show "Proxy configuration error" warning locally

**Cloud Testing:**
- ✅ Uses real Apify proxies
- ✅ Tests actual proxy routing
- ✅ Verifies IP rotation
- ⚠️ **Requires paid Apify subscription with proxy access**

---

## 📋 Testing Checklist

### Test 1: Backward Compatibility (No Proxies)
**Goal:** Verify existing functionality still works

```json
{
  "apiKey": "your-api-key",
  "documentUrl": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
  "instructions": "Extract all text",
  "saveGroundings": false,
  "useProxies": false
}
```

**Expected Output:**
- ✅ Status: Success
- ✅ `proxy_used: false`
- ✅ No proxy-related logs

---

### Test 2: Proxy Configuration (Local)
**Goal:** Verify configuration is parsed correctly

```json
{
  "apiKey": "your-api-key",
  "documentUrl": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
  "useProxies": true,
  "proxyConfiguration": {
    "useApifyProxy": true
  }
}
```

**Expected Logs (Local):**
```
[apify] INFO  Proxy support enabled - configuring Apify proxy
[apify] WARNING Proxy configuration error: ... - continuing without proxy
[apify] INFO  Initializing ADE client for document: ...
```

**Expected Output:**
- ✅ Status: Success (fallback to no proxy)
- ✅ `proxy_used: false`
- ⚠️ Warning about proxy config (normal locally)

---

### Test 3: Cloud Deployment (Real Proxies)
**Goal:** Test actual proxy functionality

#### Step 1: Deploy to Apify

```powershell
# Login to Apify
apify login

# Deploy the Actor
apify push
```

#### Step 2: Configure Test Run

In Apify Console:
1. Go to your Actor page
2. Click "Try it"
3. Use this input:

```json
{
  "apiKey": "dTM4aXkyOWdxMXJ1NTJlb3Z5aXFhOkxaczdIWWl5T1AyaFlLaXZkbUdzRks3NGs1OUlKa0V0",
  "documentUrl": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
  "instructions": "Extract all text and key information",
  "saveGroundings": true,
  "useProxies": true,
  "proxyConfiguration": {
    "useApifyProxy": true,
    "apifyProxyGroups": ["DATACENTER"]
  }
}
```

#### Step 3: Verify Results

**Expected Logs:**
```
[apify] INFO  Proxy support enabled - configuring Apify proxy
[apify] INFO  Proxy configured successfully
[apify] INFO  Using proxy: http://auto:...@proxy.apify.com:8000
[apify] INFO  Initializing ADE client for document: ...
```

**Expected Output:**
- ✅ Status: Success
- ✅ `proxy_used: true` ⭐
- ✅ Document parsed successfully

---

## 🧪 Advanced Test Scenarios

### Test 4: Residential Proxy (US)

```json
{
  "apiKey": "your-api-key",
  "documentUrl": "https://example.com/us-only-document.pdf",
  "useProxies": true,
  "proxyConfiguration": {
    "useApifyProxy": true,
    "apifyProxyGroups": ["RESIDENTIAL"],
    "apifyProxyCountry": "US"
  }
}
```

**Use Case:** Accessing geo-restricted content

---

### Test 5: Multiple Documents with IP Rotation

Run the Actor multiple times with different documents to verify IP rotation works:

```json
{
  "apiKey": "your-api-key",
  "documentUrl": "https://example.com/document-1.pdf",
  "useProxies": true,
  "proxyConfiguration": {
    "useApifyProxy": true,
    "apifyProxyGroups": ["DATACENTER"]
  }
}
```

**Verification:**
- Check logs for different proxy IPs across runs
- Verify no rate limiting issues

---

### Test 6: Error Handling (Invalid Proxy Config)

```json
{
  "apiKey": "your-api-key",
  "documentUrl": "https://example.com/document.pdf",
  "useProxies": true,
  "proxyConfiguration": {
    "useApifyProxy": false
  }
}
```

**Expected:**
- ⚠️ Warning about proxy configuration
- ✅ Graceful fallback to no proxy
- ✅ Document still processed successfully

---

## 📊 Verification Steps

### 1. Check Logs

Look for these key log messages:

**Proxy Enabled:**
```
[apify] INFO  Proxy support enabled - configuring Apify proxy
[apify] INFO  Proxy configured successfully
```

**Proxy Used:**
```
[apify] INFO  Using proxy: http://...
```

**Proxy Failed (Graceful):**
```
[apify] WARNING Proxy configuration error: ... - continuing without proxy
```

### 2. Check Output Data

Verify the dataset output includes:

```json
{
  "proxy_used": true,  // or false
  "extraction_time_seconds": 4.5,
  "document_source": "...",
  // ... other fields
}
```

### 3. Check Apify Console Stats

On Apify platform:
- Go to Run details
- Check "Proxy" tab for usage statistics
- Verify proxy requests count
- Check proxy country/type used

---

## 🐛 Troubleshooting

### Issue: "Proxy configuration error" locally

**Cause:** Apify proxies only work on the cloud platform

**Solution:** This is expected. Deploy to Apify Cloud to test real proxies.

---

### Issue: "Proxy used: false" on cloud

**Possible Causes:**
1. `useProxies` not set to `true`
2. Proxy subscription not active
3. Invalid proxy configuration

**Solution:**
```json
{
  "useProxies": true,  // Make sure this is true
  "proxyConfiguration": {
    "useApifyProxy": true  // Required
  }
}
```

---

### Issue: Actor fails with proxy enabled

**Check:**
1. Apify subscription includes proxy access
2. Proxy groups are valid (DATACENTER, RESIDENTIAL, GOOGLE_SERP)
3. Country code is valid (2-letter ISO code)

---

## 💰 Cost Considerations

**Proxy Usage Costs:**
- **Datacenter Proxies:** $0.50 per GB
- **Residential Proxies:** $5-15 per GB (varies by country)
- **LandingAI Credits:** 3.0 credits per page (separate)

**Testing Budget:**
- Test runs with 1-page PDFs cost ~3 LandingAI credits
- Proxy cost minimal for testing (few MB per request)

---

## ✅ Quick Test Commands

### Local Test (No Real Proxy)

```powershell
# PowerShell
$input = @{
    apiKey = "dTM4aXkyOWdxMXJ1NTJlb3Z5aXFhOkxaczdIWWl5T1AyaFlLaXZkbUdzRks3NGs1OUlKa0V0"
    documentUrl = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
    instructions = "Extract text"
    useProxies = $true
    proxyConfiguration = @{
        useApifyProxy = $true
    }
} | ConvertTo-Json

$input | Out-File storage\key_value_stores\default\INPUT.json -Encoding UTF8
apify run
```

### Cloud Test (Real Proxy)

```bash
# Bash
apify login
apify push
# Then run via Apify Console with proxy config
```

---

## 📈 Success Criteria

### ✅ All Tests Pass When:

1. **Without Proxies:**
   - ✅ Actor runs successfully
   - ✅ `proxy_used: false` in output
   - ✅ No errors

2. **With Proxies (Cloud):**
   - ✅ Actor runs successfully
   - ✅ `proxy_used: true` in output
   - ✅ Proxy logs show successful configuration
   - ✅ No rate limiting errors

3. **Error Handling:**
   - ✅ Graceful fallback on proxy failures
   - ✅ Clear warning messages
   - ✅ Document still processes successfully

---

## 🎯 Recommended Testing Flow

1. ✅ **Local Test:** Verify configuration parsing
2. ✅ **Deploy:** Push to Apify Cloud
3. ✅ **Cloud Test:** Run with DATACENTER proxy
4. ✅ **Verify:** Check logs and output
5. ✅ **Advanced:** Test with RESIDENTIAL proxy (optional)
6. ✅ **Production:** Use in your workflows

---

## 📚 Additional Resources

- [Apify Proxy Documentation](https://docs.apify.com/proxy)
- [Proxy Configuration Guide](https://docs.apify.com/proxy/configuration)
- [Apify Pricing](https://apify.com/pricing)

---

**Need Help?** 
- Check Actor logs for detailed error messages
- Verify Apify subscription includes proxy access
- Contact Apify support for proxy-related issues

