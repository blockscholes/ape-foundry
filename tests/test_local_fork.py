from contextlib import nullcontext
import socket

from ape_foundry.provider import FoundryForkProvider


def test_fork_reads_the_pinned_state_from_an_independent_local_chain(
    connected_provider, ethereum, accounts, monkeypatch, tmp_path,
):
    source = connected_provider
    source.mine(2)
    block = source.get_block("latest")
    address = accounts[0].address
    expected_balance = source.get_balance(address)
    network = ethereum.mainnet_fork
    monkeypatch.setattr(FoundryForkProvider, "fork_url", property(lambda self: source.http_uri))
    monkeypatch.setattr(type(network), "use_upstream_provider", lambda self: nullcontext(source))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    settings = {
        "host": f"http://127.0.0.1:{port}",
        "fork": {"ethereum": {"mainnet": {"block_number": block.number, "evm_version": "cancun"}}},
    }
    fork = FoundryForkProvider(
        name="foundry", network=network, provider_settings=settings, data_folder=tmp_path
    )
    try:
        fork.connect()
        assert fork.http_uri != source.http_uri
        assert fork.get_block("latest").hash == block.hash
        assert fork.get_balance(address) == expected_balance
        fork.mine(1)
        assert fork.get_block("latest").number == block.number + 1
        assert source.get_block("latest").hash == block.hash
    finally:
        fork.disconnect()
