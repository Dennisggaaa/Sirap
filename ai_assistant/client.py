import json, re, urllib.request, urllib.error

class AssistantClient:
    def __init__(self,base_url,api_key,model):
        self.base_url,self.api_key,self.model=base_url.strip().rstrip("/"),api_key.strip(),model.strip()

    def ask(self,messages,timeout=45):
        if not self.base_url or not self.model: raise ValueError("Set Base URL and Model in AI settings")
        if not self.api_key: raise ValueError("API Key is empty")
        payload=json.dumps({"model":self.model,"messages":messages,"temperature":0.4}).encode()
        request=urllib.request.Request(self.base_url+"/chat/completions",data=payload,method="POST",
            headers={"Content-Type":"application/json","Authorization":"Bearer "+self.api_key})
        try:
            with urllib.request.urlopen(request,timeout=timeout) as response: data=json.loads(response.read().decode())
            return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc: raise RuntimeError("API HTTP "+str(exc.code)+": "+exc.read().decode("utf-8","replace")[:1200])
        except urllib.error.URLError as exc: raise RuntimeError("Network error: "+str(exc.reason))

    @staticmethod
    def extract_code(answer):
        blocks=re.findall(r"```(?:python|py)?\s*\n(.*?)```",answer,re.I|re.S)
        return "\n\n".join(blocks).strip()
