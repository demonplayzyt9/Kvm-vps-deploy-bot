import os, asyncio, sqlite3, secrets, string, hashlib
from pathlib import Path
import discord, httpx
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN=os.environ["DISCORD_TOKEN"]; OWNER=int(os.environ["OWNER_ID"])
PREFIX=os.getenv("BOT_PREFIX","$")
DB=os.getenv("DATABASE","/opt/axionhost-kvm/data/bot.db")
AGENT=os.getenv("AGENT_URL","http://127.0.0.1:8765")
KEY=os.environ["AGENT_API_KEY"]
PUB=os.getenv("PUBLIC_SSH_HOST","")
intents=discord.Intents.default(); intents.message_content=True
bot=commands.Bot(command_prefix=PREFIX,intents=intents,help_command=None)
Path(DB).parent.mkdir(parents=True,exist_ok=True)

def init():
 c=sqlite3.connect(DB)
 c.execute("create table if not exists owners(vm text primary key, discord_id text, node text default 'local')")
 c.commit(); c.close()
def admin(ctx): return ctx.author.id==OWNER
async def api(method,path,**kw):
 async with httpx.AsyncClient(timeout=240) as client:
  r=await client.request(method,AGENT+path,headers={"X-API-Key":KEY},**kw)
  if r.is_error: raise RuntimeError(r.text[:1200])
  return r.json()
@bot.event
async def on_ready():
 init(); print(f"{bot.user} online; prefix={PREFIX}")
@bot.command(name="help")
async def help_cmd(ctx):
 await ctx.reply("**AxionHost KVM**\n`$create <name> <RAM-MB> <CPU> <DISK-GB> <SSH-PUBLIC-KEY>`\n`$manage list`\n`$manage start|stop|reboot <name>`\n`$delete <name>` (owner only)\n`$node status` (owner only)")
@bot.command()
async def create(ctx,name:str,ram_mb:int,vcpu:int,disk_gb:int,*,ssh_public_key:str):
 if not ctx.guild: return await ctx.reply("Use this command in the server.")
 if ram_mb<512 or vcpu<1 or disk_gb<5: return await ctx.reply("Minimum: 512 MB RAM, 1 CPU, 5 GB disk.")
 # Password auth is disabled; require a real SSH public key.
 if not ssh_public_key.startswith(("ssh-ed25519 ","ssh-rsa ","ecdsa-sha2-")):
  return await ctx.reply("Valid SSH public key required. Password login is disabled.")
 await ctx.reply("Provisioning KVM VM...")
 try:
  # Generate a locked root password hash; SSH key is the access method.
  salt=secrets.token_hex(8)
  pw_hash=hashlib.sha512((secrets.token_urlsafe(48)+salt).encode()).hexdigest()
  result=await api("POST","/vms",json={"owner":str(ctx.author.id),"name":name,"ram_mb":ram_mb,"vcpu":vcpu,
    "disk_gb":disk_gb,"password_hash":"$6$"+salt+"$"+pw_hash,"ssh_public_key":ssh_public_key})
  c=sqlite3.connect(DB); c.execute("insert or replace into owners(vm,discord_id) values(?,?)",(name,str(ctx.author.id))); c.commit(); c.close()
  await ctx.author.send(f"**AxionHost VPS created**\nName: `{name}`\nRAM: `{ram_mb} MB`\nCPU: `{result['vcpu']}`\nDisk: `{disk_gb} GB`\nSSH: `ssh root@{result['ssh_host']} -p {result['ssh_port']}`\nYour public key was installed. Wait for cloud-init to finish.")
  await ctx.reply("VPS request accepted. Connection details sent by DM. If DMs are closed, enable them and contact an admin.")
 except Exception as e: await ctx.reply(f"Create failed: `{e}`")
@bot.group(invoke_without_command=True)
async def manage(ctx,action=None,*args):
 if action=="list":
  rows=await api("GET","/vms")
  mine=[r for r in rows if r["owner"]==str(ctx.author.id) or admin(ctx)]
  return await ctx.reply("```"+("\n".join(f"{r['name']} | {r['ram']}MB | {r['vcpu']} CPU | {r['state']}" for r in mine) or "No VPS")[:1800]+"```")
 if action in ("start","stop","reboot","shutdown") and args:
  c=sqlite3.connect(DB); row=c.execute("select discord_id from owners where vm=?",(args[0],)).fetchone(); c.close()
  if not row or (row[0]!=str(ctx.author.id) and not admin(ctx)): return await ctx.reply("Not your VPS.")
  result=await api("POST",f"/vms/{args[0]}/{action}")
  return await ctx.reply(f"`{args[0]}`: {action} requested.")
 await ctx.reply("Usage: `$manage list` or `$manage start|stop|reboot <name>`")
@bot.command()
async def delete(ctx,name:str):
 if not admin(ctx): return await ctx.reply("Owner only.")
 await ctx.reply(f"Confirm deletion by running `{PREFIX}delete-confirm {name}`.")
@bot.command(name="delete-confirm")
async def delete_confirm(ctx,name:str):
 if not admin(ctx): return
 result=await api("DELETE",f"/vms/{name}",params={"confirm":name})
 c=sqlite3.connect(DB); c.execute("delete from owners where vm=?",(name,)); c.commit(); c.close()
 await ctx.reply(f"Deleted `{name}` and its virtual disk.")
@bot.command()
async def node(ctx,action="status"):
 if not admin(ctx): return await ctx.reply("Owner only.")
 if action!="status": return await ctx.reply("Usage: `$node status`")
 r=await api("GET","/resources")
 await ctx.reply(f"**Node resources**\nPhysical RAM: {r['physical_ram_mb']} MB\nCPUs: {r['physical_cpus']}\nFree disk: {r['free_disk_gb']} GB\nVMs: {r['domains']}")
@bot.command()
async def doctor(ctx):
 if not admin(ctx): return await ctx.reply("Owner only.")
 try:
  h=await api("GET","/health"); r=await api("GET","/resources")
  await ctx.reply(f"**AxionHost Doctor**\nAgent: online\nHypervisor: {h['hypervisor']}\nRAM: {r['physical_ram_mb']} MB\nCPU: {r['physical_cpus']}\nDisk free: {r['free_disk_gb']} GB\nVMs: {r['domains']}\nNo automatic host-level repairs are performed.")
 except Exception as e: await ctx.reply(f"Agent unavailable: `{e}`")
bot.run(TOKEN)
