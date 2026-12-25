#include <winsock2.h>
#include <windows.h>
#include <shellapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *category, *brand, *model;
    int prices[3];
} Part;

static const char *shops[] = {"森田電腦","極光數位","青禾科技"};
static const Part parts[] = {
    {"顯示卡","MSI","GeForce RTX 5070 12G VENTUS 2X OC",{21990,21390,21690}},
    {"顯示卡","MSI","GeForce RTX 5060 8G VENTUS 2X OC",{10990,11290,10890}},
    {"顯示卡","ASUS","DUAL RTX 5060 O8G",{11590,11390,11490}},
    {"顯示卡","ASUS","PRIME RTX 5070 O12G",{22590,22990,22800}},
    {"處理器 CPU","AMD","Ryzen 5 7600",{5690,5590,5790}},
    {"處理器 CPU","AMD","Ryzen 7 7800X3D",{11890,12190,11990}},
    {"處理器 CPU","Intel","Core i5-14400F",{4690,4890,4590}},
    {"處理器 CPU","Intel","Core i7-14700K",{10690,10490,10990}},
    {"固態硬碟 SSD","Samsung","990 PRO 1TB",{2990,3090,2890}},
    {"固態硬碟 SSD","Samsung","990 PRO 2TB",{4990,4890,5090}},
    {"固態硬碟 SSD","Kingston","KC3000 1TB",{2490,2690,2590}},
    {"固態硬碟 SSD","Kingston","KC3000 2TB",{4390,4490,4290}}
};
#define COUNT (sizeof(parts)/sizeof(parts[0]))

static void send_all(SOCKET client, const char *data, int length) {
    while (length > 0) {
        int sent = send(client, data, length, 0);
        if (sent <= 0) return;
        data += sent;
        length -= sent;
    }
}
static void reply(SOCKET c, const char *status, const char *type, const char *body) {
    char header[256];
    int len = (int)strlen(body);
    snprintf(header,sizeof header,"HTTP/1.1 %s\r\nContent-Type: %s; charset=utf-8\r\nContent-Length: %d\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",status,type,len);
    send_all(c,header,(int)strlen(header));
    send_all(c,body,len);
}

static void handle(SOCKET c, const char *page, const char *export_path) {
    char request[8192] = {0}, body[8192], path[128], extra;
    int used = 0, id;
    DWORD timeout = 2000;
    if (!export_path) setsockopt(c,SOL_SOCKET,SO_RCVTIMEO,(char*)&timeout,sizeof timeout);
    while (!export_path && !strstr(request,"\r\n\r\n")) {
        int n = recv(c,request+used,(int)sizeof(request)-1-used,0);
        if (n <= 0) return;
        used += n;
    }
    if (export_path) strcpy(path,export_path);
    else if (sscanf(request,"GET %127s",path)!=1) return;
    if (!strcmp(path,"/")) {
        reply(c,"200 OK","text/html",page);
        return;
    }
    int pos = 1;
    body[0] = '[';
    if (!strcmp(path,"/parts")) {
        for (int i=0;i<(int)COUNT;i++) {
            const Part *p = &parts[i];
            pos += snprintf(body+pos,sizeof body-pos,"%s[%d,\"%s\",\"%s\",\"%s\"]",
                i?",":"",i,p->category,p->brand,p->model);
            if (pos >= (int)sizeof body-2) return;
        }
    } else if (sscanf(path,"/prices/%3d%c",&id,&extra)==1 && id>=0 && id<(int)COUNT) {
        const int *prices = parts[id].prices;
        int order[] = {0,1,2};
        for (int i=0;i<3;i++) {
            for (int j=i+1;j<3;j++) {
                if (prices[order[j]] < prices[order[i]]) {
                    int temp = order[i];
                    order[i] = order[j];
                    order[j] = temp;
                }
            }
            int shop = order[i];
            pos += snprintf(body+pos,sizeof body-pos,"%s[\"%s\",%d]",i?",":"",shops[shop],prices[shop]);
        }
    } else {
        reply(c,"404 Not Found","text/plain","Not found");
        return;
    }
    strcpy(body+pos,"]");
    if (export_path) printf("\"%s\":%s",path,body);
    else reply(c,"200 OK","application/json",body);
}

int main(int argc, char **argv) {
    WCHAR path[MAX_PATH];
    if (GetModuleFileNameW(NULL,path,MAX_PATH)>=MAX_PATH) return 1;
    *wcsrchr(path,L'\\') = 0;
    SetCurrentDirectoryW(path);
    FILE *file = fopen("index.html","rb");
    if (!file) {
        puts("Place index.html beside Parts.exe. Press Enter.");
        getchar();
        return 1;
    }
    static char page[65536];
    fread(page,1,sizeof page-1,file);
    fclose(file);
    if (argc==2 && !strcmp(argv[1],"--pages")) {
        const char *script = strstr(page,"<script>");
        if (!script) return 1;
        fwrite(page,1,script-page,stdout);
        printf("<script>window.sampleData={");
        handle(INVALID_SOCKET,page,"/parts");
        for (int i=0;i<(int)COUNT;i++) {
            char route[64];
            snprintf(route,sizeof route,"/prices/%d",i);
            putchar(',');
            handle(INVALID_SOCKET,page,route);
        }
        puts("}</script>");
        puts(script);
        return 0;
    }
    WSADATA data;
    if (WSAStartup(MAKEWORD(2,2),&data)) return 1;
    SOCKET server = socket(AF_INET,SOCK_STREAM,0);
    struct sockaddr_in addr = {0};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    int size = sizeof addr;
    if (bind(server,(struct sockaddr*)&addr,size) || listen(server,16) ||
        getsockname(server,(struct sockaddr*)&addr,&size)) return 1;
    char url[64];
    snprintf(url,sizeof url,"http://127.0.0.1:%d/",ntohs(addr.sin_port));
    printf("%s\nClose this window to stop.\n",url);
    fflush(stdout);
    ShellExecuteA(NULL,"open",url,NULL,NULL,SW_SHOWNORMAL);
    for (;;) {
        SOCKET client = accept(server,NULL,NULL);
        if (client==INVALID_SOCKET) break;
        handle(client,page,NULL);
        closesocket(client);
    }
    closesocket(server);
    WSACleanup();
    return 0;
}
